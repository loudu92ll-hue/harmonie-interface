"""
Harmonie - Interface ULTRA-ÉPURÉE
Juste du texte lisible, pas de bulles, pas de couches
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
import re
import os
from ui.mystical_theme import Colors, Fonts, Drawer
from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager
from harmonie_core.speech_to_text import SpeechToText
from harmonie_core.settings_manager import SettingsManager
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.code_generator import is_code_request, generate_code, save_code_to_file

MIN_WIDTH = 800
MIN_HEIGHT = 600
FPS = 60

# === BOUTON SIMPLE ===

class SimpleButton:
    def __init__(self, rect, text, callback=None):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.hovered = False
        self.font = Fonts.get(14, bold=True)
    
    def draw(self, surface):
        Drawer.button(surface, self.rect, self.text, self.font, self.hovered)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

# === MESSAGE SIMPLE ===

class SimpleMessage:
    def __init__(self, text, is_user=True, msg_id=None):
        self.text = text
        self.is_user = is_user
        self.msg_id = msg_id
        self.font = Fonts.get(16)  # Police bien lisible
        self.links = re.findall(r'https?://\S+', text)
        self.link_rects = []
    
    def draw(self, surface, x, y, max_width=600):
        self.link_rects = []
        height = Drawer.message(surface, x, y, self.text, self.is_user, self.font, max_width)
        
        # Liens cliquables
        if self.links:
            link_font = Fonts.get(12)
            link_y = y + height + 2
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:30]}{'...' if len(link) > 30 else ''}"
                link_surf = link_font.render(link_text, True, Colors.BLUE)
                link_rect = link_surf.get_rect(topleft=(x + 30, link_y + i * 16))
                surface.blit(link_surf, link_rect)
                self.link_rects.append((link_rect, link))
            height += len(self.links) * 16 + 5
        
        return height
    
    def check_link_click(self, pos):
        for rect, link in self.link_rects:
            if rect.collidepoint(pos):
                return link
        return None

# === APPLICATION ===

class HarmonieApp:
    def __init__(self):
        pygame.init()
        
        self.settings = SettingsManager()
        
        # Taille fixe + centrage
        w, h = 1000, 700
        info = pygame.display.Info()
        x = (info.current_w - w) // 2
        y = (info.current_h - h) // 2
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"
        
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie")
        self.clock = pygame.time.Clock()
        self.running = True
        self.time_offset = 0
        
        # Composants
        self.voice = HarmonieVoice()
        self.voice.set_profile(self.settings.get("voice_profile", "chaleureuse"))
        self.conv_mgr = ConversationManager()
        self.stt = SpeechToText()
        self.reasoning = ReasoningEngine()
        
        # État
        self.messages = []
        self.input_text = ""
        self.input_active = False
        self.mic_active = False
        self.is_recording = False
        self.ollama_status = healthcheck()
        
        self._load_history()
        self.layout()
    
    def _load_history(self):
        history = self.conv_mgr.get_messages(limit=10)
        for i, msg in enumerate(history):
            is_user = msg["role"] == "user"
            self.messages.append(SimpleMessage(msg["content"], is_user=is_user, msg_id=i))
        if not self.messages:
            welcome = "Bonjour ! Je suis Harmonie. Comment puis-je vous aider ?"
            self.messages.append(SimpleMessage(welcome, is_user=False, msg_id=0))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 55)
        
        # Barres de ressources
        bar_width = min(140, w // 5)
        self.mana_rect = pygame.Rect(w - bar_width - 15, 20, bar_width, 16)
        self.energy_rect = pygame.Rect(w - bar_width - 15, 40, bar_width, 16)
        self.mana_value = 75
        self.energy_value = 90
        
        # Sidebar
        sidebar_width = max(110, w // 6)
        self.sidebar_rect = pygame.Rect(15, 80, sidebar_width, h - 170)
        btn_h = 28
        btn_sp = 4
        self.buttons = [
            SimpleButton(pygame.Rect(22, 88, sidebar_width - 14, btn_h), "Journal", 
                         callback=lambda: self.open_panel("journal")),
            SimpleButton(pygame.Rect(22, 88 + btn_h + btn_sp, sidebar_width - 14, btn_h), "Sortilèges",
                         callback=lambda: self.open_panel("sortileges")),
            SimpleButton(pygame.Rect(22, 88 + 2*(btn_h + btn_sp), sidebar_width - 14, btn_h), "Lexique",
                         callback=lambda: self.open_panel("lexique")),
            SimpleButton(pygame.Rect(22, 88 + 3*(btn_h + btn_sp), sidebar_width - 14, btn_h), "Params",
                         callback=lambda: self.open_panel("params")),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 18
        chat_width = w - chat_x - 10
        chat_height = h - 170
        self.chat_rect = pygame.Rect(chat_x, 80, chat_width, chat_height)
        
        # Zone de saisie
        input_y = h - 80
        mic_size = 24
        send_width = 60
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - mic_size - send_width - 15, 32)
        self.send_btn = SimpleButton(
            pygame.Rect(w - send_width - 12, input_y, send_width, 32),
            "Envoyer", callback=self.send_message
        )
        self.mic_rect = pygame.Rect(w - send_width - 12 - mic_size - 5, input_y + 4, mic_size, mic_size)
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 40, w - 30, 25)
    
    def open_panel(self, name: str):
        self.voice.speak(f"Ouverture de {name}.", add_personality=False)
        if name == "sortileges":
            profiles = ["chaleureuse", "mystique", "dynamique", "douce"]
            current = self.settings.get("voice_profile", "chaleureuse")
            idx = profiles.index(current) if current in profiles else 0
            nxt = profiles[(idx + 1) % len(profiles)]
            self.voice.set_profile(nxt)
            self.settings.set("voice_profile", nxt)
        elif name == "params":
            self.settings.set("gem_theme", "sapphire" if self.settings.get("gem_theme") == "amethyst" else "amethyst")
    
    def toggle_mic(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            threading.Thread(target=self._process_recording, daemon=True).start()
        else:
            self.is_recording = True
            self.mic_active = True
            self.stt.start_recording()
            self.voice.speak("Je vous écoute...", add_personality=False)
            threading.Timer(10.0, self._auto_stop).start()
    
    def _auto_stop(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            threading.Thread(target=self._process_recording, daemon=True).start()
    
    def _process_recording(self):
        audio = self.stt.stop_recording()
        if audio:
            text = self.stt.transcribe(audio)
            if text:
                self.input_text = text
                self.send_message()
    
    def send_message(self):
        if not self.input_text.strip():
            return
        
        text = self.input_text
        self.input_text = ""
        self.input_active = False
        
        self.messages.append(SimpleMessage(text, is_user=True, msg_id=len(self.messages)))
        self.conv_mgr.add_message("user", text)
        
        threading.Thread(target=self._ask, args=(text,), daemon=True).start()
    
    def _ask(self, user_text: str):
        thinking_id = f"thinking_{time.time()}"
        self.messages.append(SimpleMessage("Je réfléchis...", is_user=False, msg_id=thinking_id))
        
        try:
            if is_code_request(user_text):
                result = generate_code(user_text)
                if result["status"] == "ok":
                    code = result["code"]
                    path = save_code_to_file(code, f"code_{int(time.time())}.py")
                    reply = f"Code généré : {path}\n\n{code[:200]}{'...' if len(code) > 200 else ''}"
                else:
                    reply = f"Erreur : {result.get('error')}"
            else:
                prompt = self.reasoning.get_enhanced_prompt(user_text)
                result = generate(prompt)
                reply = result["response"] if result["status"] == "ok" else f"Erreur : {result.get('error')}"
        except Exception as e:
            reply = f"Erreur : {str(e)}"
        
        self.messages = [m for m in self.messages if m.msg_id != thinking_id]
        self.messages.append(SimpleMessage(reply, is_user=False, msg_id=f"resp_{time.time()}"))
        self.conv_mgr.add_message("assistant", reply, {})
        
        w, h = self.screen.get_size()
        self.settings.set("window_width", w)
        self.settings.set("window_height", h)
        
        self.voice.speak(reply[:150], add_personality=True)
    
    def draw_header(self):
        Drawer.panel(self.screen, self.header_rect)
        
        # Titre centré
        title_font = Fonts.get(24, bold=True)
        title = title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        self.screen.blit(title, title.get_rect(center=(self.screen.get_width()//2, 35)))
        
        # Barres
        Drawer.resource_bar(self.screen, self.mana_rect, self.mana_value, 100, Colors.MANA, Colors.MANA_BG, f"Mana: {self.mana_value}")
        Drawer.resource_bar(self.screen, self.energy_rect, self.energy_value, 100, Colors.ENERGY, Colors.ENERGY_BG, f"Énergie: {self.energy_value}")
    
    def draw_sidebar(self):
        Drawer.panel(self.screen, self.sidebar_rect)
        mouse = pygame.mouse.get_pos()
        for btn in self.buttons:
            btn.update_hover(mouse)
            btn.draw(self.screen)
    
    def draw_chat(self):
        Drawer.panel(self.screen, self.chat_rect)
        
        y = self.chat_rect.y + 15
        x_left = self.chat_rect.x + 10
        x_right = self.chat_rect.right - 10
        max_y = self.chat_rect.bottom - 10
        max_w = self.chat_rect.width - 60
        
        for msg in self.messages[-8:]:
            if y > max_y - 60:
                break
            if msg.is_user:
                h = msg.draw(self.screen, x_right, y, max_w)
            else:
                h = msg.draw(self.screen, x_left, y, max_w)
            y += h + 10
    
    def draw_input(self):
        # Zone de saisie
        bg = Colors.BUTTON_HOVER if self.input_active else Colors.BUTTON_BG
        pygame.draw.rect(self.screen, bg, self.input_rect, border_radius=6)
        pygame.draw.rect(self.screen, Colors.GOLD, self.input_rect, 1, border_radius=6)
        
        font = Fonts.get(14)
        if self.input_text:
            t = font.render(self.input_text, True, Colors.TEXT)
            self.screen.blit(t, (self.input_rect.x + 8, self.input_rect.centery - 8))
        elif not self.input_active:
            p = font.render("Écrivez ou parlez...", True, Colors.TEXT_DIM)
            self.screen.blit(p, (self.input_rect.x + 8, self.input_rect.centery - 8))
        
        # Curseur
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                tw = font.size(self.input_text)[0]
                cx = self.input_rect.x + 8 + tw
            else:
                cx = self.input_rect.x + 8
            pygame.draw.line(self.screen, Colors.GOLD, (cx, self.input_rect.y + 4), (cx, self.input_rect.bottom - 4), 2)
        
        # Boutons
        self.send_btn.update_hover(pygame.mouse.get_pos())
        self.send_btn.draw(self.screen)
        
        # Micro
        mic_color = Colors.ENERGY if self.mic_active else Colors.TEXT_DIM
        pygame.draw.circle(self.screen, mic_color, self.mic_rect.center, self.mic_rect.width // 2)
        mic_font = Fonts.get(9, bold=True)
        mic_text = "STOP" if self.is_recording else "MIC"
        mic_surf = mic_font.render(mic_text, True, Colors.TEXT)
        self.screen.blit(mic_surf, mic_surf.get_rect(center=self.mic_rect.center))
    
    def draw_status(self):
        Drawer.panel(self.screen, self.status_rect, border=Colors.TEXT_DIM)
        ollama = "OK" if self.ollama_status.get("status") == "ok" else "ERR"
        mic = "REC" if self.is_recording else "off"
        text = f"Harmonie | Ollama: {ollama} | Micro: {mic} | {len(self.messages)} messages"
        font = Fonts.get(11)
        t = font.render(text, True, Colors.TEXT_DIM)
        self.screen.blit(t, (self.status_rect.x + 8, self.status_rect.centery - 7))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            nw = max(MIN_WIDTH, event.w)
            nh = max(MIN_HEIGHT, event.h)
            self.screen = pygame.display.set_mode((nw, nh), pygame.RESIZABLE)
            self.layout()
            self.settings.set("window_width", nw)
            self.settings.set("window_height", nh)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            for btn in self.buttons:
                if btn.is_clicked(pos) and btn.callback:
                    btn.callback()
            
            if self.send_btn.is_clicked(pos):
                self.send_message()
            
            if self.mic_rect.collidepoint(pos):
                self.toggle_mic()
            
            for msg in self.messages:
                link = msg.check_link_click(pos)
                if link:
                    webbrowser.open(link)
                    break
            
            if self.input_rect.collidepoint(pos):
                self.input_active = True
            else:
                self.input_active = False
        
        elif event.type == pygame.KEYDOWN and self.input_active:
            if event.key == pygame.K_RETURN:
                self.send_message()
            elif event.key == pygame.K_BACKSPACE:
                self.input_text = self.input_text[:-1]
            elif event.key == pygame.K_ESCAPE:
                self.input_active = False
            elif event.unicode.isprintable():
                self.input_text += event.unicode
    
    def run(self):
        while self.running:
            self.time_offset += 0.016
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.handle_input(event)
            
            if int(self.time_offset) % 30 == 0:
                self.ollama_status = healthcheck()
            
            w, h = self.screen.get_size()
            Drawer.background(self.screen, w, h, self.time_offset)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        self.stt.cleanup()
        close_ollama()
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
