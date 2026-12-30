"""
Harmonie - Interface avec Double Thème
Thème A : Dark Glassmorphism | Thème B : Light Editorial
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
import re
import os
from ui.mystical_theme import Colors, Fonts, ThemeDrawer, ThemeA, ThemeB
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
    def __init__(self, rect, text, callback=None, primary=False):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.primary = primary
        self.hovered = False
        self.font = Fonts.get(13, bold=primary)
    
    def draw(self, surface, theme):
        if self.primary:
            ThemeDrawer.primary_button(surface, self.rect, self.text, theme, self.font)
        else:
            ThemeDrawer.secondary_button(surface, self.rect, self.text, theme, self.font)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

# === SIDEBAR ITEM ===

class SidebarItem:
    def __init__(self, rect, icon, label, callback=None):
        self.rect = rect
        self.icon = icon
        self.label = label
        self.callback = callback
    
    def draw(self, surface, theme, active=False):
        ThemeDrawer.sidebar_item(surface, self.rect, self.icon, self.label, theme, active)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

# === MESSAGE ===

class ChatMessage:
    def __init__(self, text, is_user=True, msg_id=None):
        self.text = text
        self.is_user = is_user
        self.msg_id = msg_id
        self.font = Fonts.get(15)
        self.links = re.findall(r'https?://\S+', text)
        self.link_rects = []
    
    def draw(self, surface, x, y, theme, max_width=500):
        self.link_rects = []
        height = ThemeDrawer.message_bubble(surface, x, y, self.text, self.is_user, theme, self.font, max_width)
        
        # Liens
        if self.links:
            link_font = Fonts.get(11)
            link_y = y + height - 10
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:25]}{'...' if len(link) > 25 else ''}"
                link_surf = link_font.render(link_text, True, theme.ACCENT)
                link_rect = link_surf.get_rect(topleft=(x + 45, link_y + i * 14))
                surface.blit(link_surf, link_rect)
                self.link_rects.append((link_rect, link))
        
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
        
        # Thème actif (A ou B)
        self.theme_name = self.settings.get("theme", "A")
        self.theme = ThemeDrawer.get_theme(self.theme_name)
        
        # Taille fixe + centrage
        w, h = 1000, 700
        info = pygame.display.Info()
        x = (info.current_w - w) // 2
        y = (info.current_h - h) // 2
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"
        
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie - Assistant IA")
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
        self.active_sidebar = "agents"
        
        self._load_history()
        self.layout()
    
    def _load_history(self):
        history = self.conv_mgr.get_messages(limit=10)
        for i, msg in enumerate(history):
            is_user = msg["role"] == "user"
            self.messages.append(ChatMessage(msg["content"], is_user=is_user, msg_id=i))
        if not self.messages:
            welcome = "Bonjour ! Comment puis-je vous aider aujourd'hui ?"
            self.messages.append(ChatMessage(welcome, is_user=False, msg_id=0))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        theme = self.theme
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 60)
        
        # Sidebar (verticale à gauche)
        sidebar_width = 90
        self.sidebar_rect = pygame.Rect(15, 85, sidebar_width, h - 170)
        item_h = 70
        item_sp = 5
        self.sidebar_items = [
            SidebarItem(pygame.Rect(20, 90, sidebar_width - 10, item_h), "👤", "Agents", 
                        callback=lambda: self.set_sidebar("agents")),
            SidebarItem(pygame.Rect(20, 90 + item_h + item_sp, sidebar_width - 10, item_h), "🕐", "Historique",
                        callback=lambda: self.set_sidebar("historique")),
            SidebarItem(pygame.Rect(20, 90 + 2*(item_h + item_sp), sidebar_width - 10, item_h), "⚙️", "Paramètres",
                        callback=lambda: self.set_sidebar("params")),
            SidebarItem(pygame.Rect(20, 90 + 3*(item_h + item_sp), sidebar_width - 10, item_h), "⏻", "Système",
                        callback=lambda: self.set_sidebar("system")),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 25
        chat_width = w - chat_x - 15
        chat_height = h - 170
        self.chat_rect = pygame.Rect(chat_x, 85, chat_width, chat_height)
        
        # Zone de saisie
        input_y = h - 80
        input_height = 50
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - 200, input_height)
        
        # Boutons de saisie
        btn_y = input_y + 5
        self.mic_btn_rect = pygame.Rect(w - 190, btn_y, 35, 35)
        self.enter_btn_rect = pygame.Rect(w - 145, btn_y, 80, 35)
        self.send_btn = SimpleButton(
            pygame.Rect(w - 55, btn_y, 45, 35),
            "Valider", callback=self.send_message, primary=True
        )
        
        # Bouton changement de thème (en haut à droite du header)
        self.theme_btn_rect = pygame.Rect(w - 100, 25, 80, 30)
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 40, w - 30, 25)
    
    def set_sidebar(self, name: str):
        self.active_sidebar = name
        if name == "params":
            # Changer de thème
            self.theme_name = "B" if self.theme_name == "A" else "A"
            self.theme = ThemeDrawer.get_theme(self.theme_name)
            self.settings.set("theme", self.theme_name)
            self.voice.speak(f"Thème {self.theme_name} activé.", add_personality=False)
        elif name == "agents":
            self.voice.speak("Agents actifs.", add_personality=False)
        elif name == "historique":
            self.voice.speak("Historique des conversations.", add_personality=False)
        elif name == "system":
            self.voice.speak("Système.", add_personality=False)
    
    def toggle_theme(self):
        self.theme_name = "B" if self.theme_name == "A" else "A"
        self.theme = ThemeDrawer.get_theme(self.theme_name)
        self.settings.set("theme", self.theme_name)
        self.voice.speak(f"Thème {self.theme_name} activé.", add_personality=False)
    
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
        
        self.messages.append(ChatMessage(text, is_user=True, msg_id=len(self.messages)))
        self.conv_mgr.add_message("user", text)
        
        threading.Thread(target=self._ask, args=(text,), daemon=True).start()
    
    def _ask(self, user_text: str):
        thinking_id = f"thinking_{time.time()}"
        self.messages.append(ChatMessage("Je réfléchis...", is_user=False, msg_id=thinking_id))
        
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
        self.messages.append(ChatMessage(reply, is_user=False, msg_id=f"resp_{time.time()}"))
        self.conv_mgr.add_message("assistant", reply, {})
        
        w, h = self.screen.get_size()
        self.settings.set("window_width", w)
        self.settings.set("window_height", h)
        
        self.voice.speak(reply[:150], add_personality=True)
    
    def draw_header(self):
        theme = self.theme
        ThemeDrawer.panel(self.screen, self.header_rect, theme, theme.RADIUS_PANEL)
        
        # Logo
        logo_size = 36
        logo_rect = pygame.Rect(self.header_rect.x + 15, self.header_rect.y + 12, logo_size, logo_size)
        if theme.name == "Dark Glassmorphism":
            pygame.draw.circle(self.screen, theme.ACCENT, logo_rect.center, logo_size // 2)
            pygame.draw.circle(self.screen, theme.ACCENT_LIGHT, logo_rect.center, logo_size // 2, 2)
        else:
            pygame.draw.rect(self.screen, theme.ACCENT, logo_rect, border_radius=6)
        
        logo_font = Fonts.get(18, bold=True)
        logo_surf = logo_font.render("H", True, (255, 255, 255))
        self.screen.blit(logo_surf, logo_surf.get_rect(center=logo_rect.center))
        
        # Titre
        title_font = Fonts.get(20, bold=True)
        title = title_font.render("HARMONIE", True, theme.TEXT)
        self.screen.blit(title, (logo_rect.right + 12, self.header_rect.y + 10))
        
        # Sous-titre
        sub_font = Fonts.get(11)
        if theme.name == "Dark Glassmorphism":
            sub = sub_font.render("// Assistant IA", True, theme.TEXT_DIM)
        else:
            sub = sub_font.render("Assistant IA v2.4", True, theme.TEXT_DIM)
        self.screen.blit(sub, (logo_rect.right + 12, self.header_rect.y + 35))
        
        # Infos latence (thème A) ou dropdown (thème B)
        if theme.name == "Dark Glassmorphism":
            info_font = Fonts.get(11)
            info = info_font.render("Latence: 24ms • Modèle: Harmonie-Pro", True, theme.TEXT_DIM)
            self.screen.blit(info, (self.header_rect.right - info.get_width() - 15, self.header_rect.centery - 7))
        else:
            # Bouton dropdown
            drop_rect = pygame.Rect(self.header_rect.right - 130, self.header_rect.y + 15, 115, 30)
            pygame.draw.rect(self.screen, theme.BUTTON_BG, drop_rect, border_radius=6)
            pygame.draw.rect(self.screen, theme.BORDER, drop_rect, 1, border_radius=6)
            drop_font = Fonts.get(12)
            drop_text = drop_font.render("👤 Agent Général ▼", True, theme.TEXT)
            self.screen.blit(drop_text, drop_text.get_rect(center=drop_rect.center))
        
        # Bouton changement de thème
        theme_font = Fonts.get(11)
        theme_text = theme_font.render(f"Thème {self.theme_name}", True, theme.TEXT_DIM)
        self.screen.blit(theme_text, theme_text.get_rect(midright=(self.theme_btn_rect.right, self.theme_btn_rect.centery)))
    
    def draw_sidebar(self):
        theme = self.theme
        ThemeDrawer.panel(self.screen, self.sidebar_rect, theme, theme.RADIUS_PANEL)
        
        for item in self.sidebar_items:
            active = (item.label.lower() == self.active_sidebar or 
                      (self.active_sidebar == "params" and item.label == "Paramètres"))
            item.draw(self.screen, theme, active)
    
    def draw_chat(self):
        theme = self.theme
        ThemeDrawer.panel(self.screen, self.chat_rect, theme, theme.RADIUS_PANEL)
        
        y = self.chat_rect.y + 15
        x_left = self.chat_rect.x + 15
        x_right = self.chat_rect.right - 15
        max_y = self.chat_rect.bottom - 15
        max_w = self.chat_rect.width - 60
        
        for msg in self.messages[-8:]:
            if y > max_y - 60:
                break
            if msg.is_user:
                h = msg.draw(self.screen, x_right, y, theme, max_w)
            else:
                h = msg.draw(self.screen, x_left, y, theme, max_w)
            y += h
    
    def draw_input(self):
        theme = self.theme
        ThemeDrawer.input_area(self.screen, self.input_rect, theme, text=self.input_text, active=self.input_active)
        
        # Curseur
        if self.input_active and int(time.time() * 2) % 2 == 0:
            font = Fonts.get(14)
            if self.input_text:
                tw = font.size(self.input_text)[0]
                cx = self.input_rect.x + 12 + tw
            else:
                cx = self.input_rect.x + 12
            pygame.draw.line(self.screen, theme.ACCENT, (cx, self.input_rect.y + 8), (cx, self.input_rect.bottom - 8), 2)
        
        # Bouton micro
        mic_color = theme.ENERGY if self.mic_active else theme.TEXT_DIM
        pygame.draw.circle(self.screen, mic_color, self.mic_btn_rect.center, self.mic_btn_rect.width // 2)
        mic_font = Fonts.get(10, bold=True)
        mic_text = "STOP" if self.is_recording else "🎤"
        mic_surf = mic_font.render(mic_text, True, (255, 255, 255) if self.mic_active else theme.TEXT)
        self.screen.blit(mic_surf, mic_surf.get_rect(center=self.mic_btn_rect.center))
        
        # Bouton Entrée/Sortie
        ThemeDrawer.secondary_button(self.screen, self.enter_btn_rect, "Entrée / Sortie", theme)
        
        # Bouton Valider
        self.send_btn.draw(self.screen, theme)
    
    def draw_status(self):
        theme = self.theme
        ollama = "En ligne" if self.ollama_status.get("status") == "ok" else "Hors ligne"
        model = "Modèle local" if theme.name == "Dark Glassmorphism" else "Connecté"
        text = f"Harmonie  |  {ollama}  •  {model}  |  {len(self.messages)} message{'s' if len(self.messages) > 1 else ''}"
        font = Fonts.get(11)
        t = font.render(text, True, theme.TEXT_DIM)
        self.screen.blit(t, (self.status_rect.x + 5, self.status_rect.centery - 7))
    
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
            
            # Sidebar items
            for item in self.sidebar_items:
                if item.is_clicked(pos) and item.callback:
                    item.callback()
            
            # Bouton changement de thème
            if self.theme_btn_rect.collidepoint(pos):
                self.toggle_theme()
            
            # Bouton envoyer
            if self.send_btn.is_clicked(pos):
                self.send_message()
            
            # Bouton micro
            if self.mic_btn_rect.collidepoint(pos):
                self.toggle_mic()
            
            # Liens
            for msg in self.messages:
                link = msg.check_link_click(pos)
                if link:
                    webbrowser.open(link)
                    break
            
            # Zone de saisie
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
            ThemeDrawer.background(self.screen, w, h, self.theme, self.time_offset)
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
