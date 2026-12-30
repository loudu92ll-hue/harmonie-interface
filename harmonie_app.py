"""
Harmonie - Interface épurée et simplifiée
Une seule bordure fine, avatars simples, boutons propres
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
import re
import os
from ui.mystical_theme import Colors, Fonts, OrnateDrawer
from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager
from harmonie_core.speech_to_text import SpeechToText
from harmonie_core.settings_manager import SettingsManager
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.code_generator import is_code_request, generate_code, save_code_to_file

# === CONFIGURATION ===
MIN_WIDTH = 800
MIN_HEIGHT = 600
FPS = 60

# === CLASSES UI ÉPURÉES ===

class Medallion:
    """Avatar simple : cercle + lettre"""
    def __init__(self, center, radius, color, icon_text="", callback=None):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.callback = callback
        self.font = Fonts.get_font(14, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_simple_medallion(surface, self.center, self.radius, self.color)
        if self.icon_text:
            text = self.font.render(self.icon_text, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=self.center)
            surface.blit(text, text_rect)
    
    def is_clicked(self, pos):
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        return dx*dx + dy*dy <= self.radius*self.radius

class FantasyButton:
    """Bouton simple et propre"""
    def __init__(self, rect, text, callback=None):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.hovered = False
        self.font = Fonts.get_font(14, bold=True)  # Police plus grande
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button(surface, self.rect, self.text, self.font, self.hovered)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    """Carte de message style Nexus (pas de bulle)"""
    def __init__(self, text, is_user=True, max_width=500, bubble_id=None):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.bubble_id = bubble_id
        self.font = Fonts.get_font(16)  # Police plus grande pour lisibilité
        self.avatar_radius = 18
        self.padding = 12
        self.links = self._extract_links(text)
        self.link_rects = []
        self.calculate_size()
    
    def _extract_links(self, text):
        return re.findall(r'https?://\S+', text)
    
    def calculate_size(self):
        words = self.text.split(' ')
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            test_width = self.font.size(test_line)[0]
            if test_width > self.max_width - 2*self.padding - 40:  # Espace pour avatar
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    lines.append(word)
            else:
                current_line.append(word)
        if current_line:
            lines.append(' '.join(current_line))
        
        self.lines = lines
        self.line_height = self.font.get_height() + 4
        self.text_height = len(lines) * self.line_height
        self.links_height = len(self.links) * 16 if self.links else 0
        self.width = min(self.max_width, max(self.font.size(line)[0] for line in lines) + 2*self.padding + 40)
        self.height = self.text_height + 2*self.padding + self.links_height
    
    def draw(self, surface, x, y):
        self.link_rects = []
        
        if self.is_user:
            # Utilisateur : carte alignée à droite
            card_x = x - self.width
            avatar_x = x - self.width - self.avatar_radius*2 - 10
        else:
            # Harmonie : carte alignée à gauche
            card_x = x + self.avatar_radius*2 + 10
            avatar_x = x
        
        card_rect = pygame.Rect(card_x, y, self.width, self.height)
        
        # Avatar simple
        avatar_center = (avatar_x + self.avatar_radius, y + self.avatar_radius)
        avatar_color = Colors.AVATAR_USER if self.is_user else Colors.AVATAR_HARMONIE
        OrnateDrawer.draw_simple_medallion(surface, avatar_center, self.avatar_radius, avatar_color)
        
        # Lettre dans l'avatar
        icon_font = Fonts.get_font(12, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_surface = icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_surface, icon_rect)
        
        # Carte de message (pas de bulle)
        OrnateDrawer.draw_message_card(surface, card_rect, self.is_user, self.lines, self.font, self.padding)
        
        # Séparateur sous la carte
        sep_y = y + self.height + 5
        if self.is_user:
            OrnateDrawer.draw_message_separator(surface, card_x, card_rect.right, sep_y, Colors.CRYSTAL_BLUE)
        else:
            OrnateDrawer.draw_message_separator(surface, card_x, card_rect.right, sep_y, Colors.MYSTIC_GOLD)
        
        # Liens cliquables
        if self.links:
            link_y = y + self.padding + self.text_height + 3
            link_font = Fonts.get_font(11)
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:25]}{'...' if len(link) > 25 else ''}"
                link_surface = link_font.render(link_text, True, Colors.CRYSTAL_BLUE)
                link_rect = link_surface.get_rect(topleft=(card_x + self.padding, link_y + i*16))
                surface.blit(link_surface, link_rect)
                self.link_rects.append((link_rect, link))
        
        return self.height + 10  # Espace pour le séparateur
    
    def check_link_click(self, pos):
        for rect, link in self.link_rects:
            if rect.collidepoint(pos):
                return link
        return None

# === FENÊTRE PRINCIPALE ===
class HarmonieApp:
    def __init__(self):
        pygame.init()
        
        self.settings = SettingsManager()
        
        # Taille fixe + centrage
        w, h = 1000, 700
        info_temp = pygame.display.Info()
        screen_w, screen_h = info_temp.current_w, info_temp.current_h
        x = (screen_w - w) // 2
        y = (screen_h - h) // 2
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"
        
        self.gem_theme = self.settings.get("gem_theme", "amethyst")
        self.nebula_theme = self.settings.get("nebula_theme", "violet")
        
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
            self.messages.append(ChatBubble(msg["content"], is_user=is_user, bubble_id=i))
        if not self.messages:
            welcome = "Bonjour ! Je suis Harmonie. Comment puis-je vous aider ?"
            self.messages.append(ChatBubble(welcome, is_user=False, bubble_id=0))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 60)
        self.logo_medallion = Medallion(
            center=(50, 45), radius=18,
            color=Colors.CRYSTAL_BLUE, icon_text="H"
        )
        
        # Barres de ressources
        bar_width = min(150, w // 5)
        self.mana_bar_rect = pygame.Rect(w - bar_width - 15, 22, bar_width, 18)
        self.energy_bar_rect = pygame.Rect(w - bar_width - 15, 44, bar_width, 18)
        self.mana_value = 75
        self.energy_value = 90
        
        # Sidebar
        sidebar_width = max(120, w // 6)
        self.sidebar_rect = pygame.Rect(15, 85, sidebar_width, h - 190)
        btn_height = 30
        btn_spacing = 5
        self.buttons = [
            FantasyButton(pygame.Rect(22, 95, sidebar_width - 14, btn_height), "Journal",
                          callback=lambda: self.open_panel("journal")),
            FantasyButton(pygame.Rect(22, 95 + btn_height + btn_spacing, sidebar_width - 14, btn_height), "Sortilèges",
                          callback=lambda: self.open_panel("sortileges")),
            FantasyButton(pygame.Rect(22, 95 + 2*(btn_height + btn_spacing), sidebar_width - 14, btn_height), "Lexique",
                          callback=lambda: self.open_panel("lexique")),
            FantasyButton(pygame.Rect(22, 95 + 3*(btn_height + btn_spacing), sidebar_width - 14, btn_height), "Params",
                          callback=lambda: self.open_panel("params")),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 20
        chat_width = w - chat_x - 10
        chat_height = h - 190
        self.chat_rect = pygame.Rect(chat_x, 85, chat_width, chat_height)
        
        # Zone de saisie
        input_y = h - 90
        mic_size = 28
        send_width = 65
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - mic_size - send_width - 20, 35)
        self.send_button = FantasyButton(
            pygame.Rect(w - send_width - 15, input_y, send_width, 35),
            "Envoyer", callback=self.send_message
        )
        self.mic_medallion = Medallion(
            center=(w - send_width - 15 - mic_size//2 - 5, input_y + 17),
            radius=mic_size//2,
            color=Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY,
            icon_text="MIC" if not self.is_recording else "STOP",
            callback=self.toggle_mic
        )
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 45, w - 30, 30)
    
    def open_panel(self, panel_name: str):
        self.voice.speak(f"Ouverture de {panel_name}.", add_personality=False)
        if panel_name == "sortileges":
            profiles = ["chaleureuse", "mystique", "dynamique", "douce"]
            current = self.settings.get("voice_profile", "chaleureuse")
            idx = profiles.index(current) if current in profiles else 0
            next_profile = profiles[(idx + 1) % len(profiles)]
            self.voice.set_profile(next_profile)
            self.settings.set("voice_profile", next_profile)
        elif panel_name == "params":
            self.gem_theme = "sapphire" if self.gem_theme == "amethyst" else "amethyst"
            self.settings.set("gem_theme", self.gem_theme)
    
    def toggle_mic(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            self.mic_medallion.color = Colors.TEXT_SECONDARY
            self.mic_medallion.icon_text = "MIC"
            threading.Thread(target=self._process_recording, daemon=True).start()
        else:
            self.is_recording = True
            self.mic_active = True
            self.mic_medallion.color = Colors.ENERGY_BAR
            self.mic_medallion.icon_text = "STOP"
            self.stt.start_recording()
            self.voice.speak("Je vous écoute...", add_personality=False)
            threading.Timer(10.0, self._auto_stop_recording).start()
    
    def _auto_stop_recording(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            self.mic_medallion.color = Colors.TEXT_SECONDARY
            self.mic_medallion.icon_text = "MIC"
            threading.Thread(target=self._process_recording, daemon=True).start()
    
    def _process_recording(self):
        audio_data = self.stt.stop_recording()
        if audio_data:
            text = self.stt.transcribe(audio_data)
            if text:
                self.input_text = text
                self.send_message()
    
    def send_message(self):
        if not self.input_text.strip():
            return
        
        user_text = self.input_text
        self.input_text = ""
        self.input_active = False
        
        user_bubble = ChatBubble(user_text, is_user=True, bubble_id=len(self.messages))
        self.messages.append(user_bubble)
        self.conv_mgr.add_message("user", user_text)
        
        threading.Thread(target=self._ask_ollama, args=(user_text,), daemon=True).start()
    
    def _ask_ollama(self, user_text: str):
        thinking_id = f"thinking_{time.time()}_{id(user_text)}"
        thinking_bubble = ChatBubble("Je réfléchis...", is_user=False, bubble_id=thinking_id)
        self.messages.append(thinking_bubble)
        
        try:
            if is_code_request(user_text):
                result = generate_code(user_text)
                if result["status"] == "ok":
                    code = result["code"]
                    filename = f"code_{int(time.time())}.py"
                    file_path = save_code_to_file(code, filename)
                    reply = f"Code généré : {file_path}\n\n{code[:300]}{'...' if len(code) > 300 else ''}"
                else:
                    reply = f"Erreur : {result.get('error', 'inconnue')}"
            else:
                enhanced_prompt = self.reasoning.get_enhanced_prompt(user_text)
                result = generate(enhanced_prompt)
                if result["status"] == "ok":
                    reply = result["response"]
                else:
                    reply = f"Erreur : {result.get('error', 'inconnue')}"
        except Exception as e:
            reply = f"Erreur : {str(e)}"
        
        self.messages = [m for m in self.messages if m.bubble_id != thinking_id]
        
        response_bubble = ChatBubble(reply, is_user=False, bubble_id=f"response_{time.time()}")
        self.messages.append(response_bubble)
        self.conv_mgr.add_message("assistant", reply, {})
        
        w, h = self.screen.get_size()
        self.settings.set("window_width", w)
        self.settings.set("window_height", h)
        
        self.voice.speak(reply[:150], add_personality=True)
    
    def draw_header(self):
        OrnateDrawer.draw_shadow(self.screen, self.header_rect, offset=3, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.header_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_simple_border(self.screen, self.header_rect, Colors.BORDER, 2, 10)
        
        # Titre centré
        title_font = Fonts.get_font(22, bold=True)
        title_text = title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_rect = title_text.get_rect(center=(self.screen.get_width()//2, 35))
        self.screen.blit(title_text, title_rect)
        
        # Logo à gauche
        self.logo_medallion.draw(self.screen)
        
        # Barres
        OrnateDrawer.draw_resource_bar(
            self.screen, self.mana_bar_rect, self.mana_value, 100,
            Colors.MANA_BAR, Colors.MANA_BAR_BG, f"Mana: {self.mana_value}"
        )
        OrnateDrawer.draw_resource_bar(
            self.screen, self.energy_bar_rect, self.energy_value, 100,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_BG, f"Énergie: {self.energy_value}"
        )
    
    def draw_sidebar(self):
        OrnateDrawer.draw_shadow(self.screen, self.sidebar_rect, offset=3, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.sidebar_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_simple_border(self.screen, self.sidebar_rect, Colors.BORDER_DARK, 1, 10)
        
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        OrnateDrawer.draw_shadow(self.screen, self.chat_rect, offset=3, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.chat_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_simple_border(self.screen, self.chat_rect, Colors.BORDER_DARK, 1, 10)
        
        y_offset = self.chat_rect.y + 15
        x_start = self.chat_rect.x + 40
        x_end = self.chat_rect.right - 40
        max_y = self.chat_rect.bottom - 15
        
        for msg in self.messages[-8:]:
            if y_offset > max_y - 70:
                break
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 15
    
    def draw_input(self):
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        OrnateDrawer.draw_shadow(self.screen, self.input_rect, offset=2, alpha=50, border_radius=8)
        pygame.draw.rect(self.screen, input_bg, self.input_rect, border_radius=8)
        OrnateDrawer.draw_simple_border(self.screen, self.input_rect, Colors.BORDER, 1, 8)
        
        label_font = Fonts.get_font(12)
        if self.input_text:
            text_surface = label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 10, self.input_rect.centery - 7))
        elif not self.input_active:
            placeholder = label_font.render("Écrivez ou parlez...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 10, self.input_rect.centery - 7))
        
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 10 + text_width
            else:
                cursor_x = self.input_rect.x + 10
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 5), 
                           (cursor_x, self.input_rect.bottom - 5), 2)
        
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        pygame.draw.rect(self.screen, Colors.PANEL_BG, self.status_rect, border_radius=8)
        OrnateDrawer.draw_simple_border(self.screen, self.status_rect, Colors.BORDER_DARK, 1, 8)
        
        ollama_text = "Ollama: OK" if self.ollama_status.get("status") == "ok" else "Ollama: ERREUR"
        mic_text = "REC" if self.is_recording else "off"
        status_text = f"Harmonie | {ollama_text} | Micro: {mic_text} | {len(self.messages)} msgs"
        label_font = Fonts.get_font(10)
        text_surface = label_font.render(status_text, True, Colors.TEXT_SECONDARY)
        self.screen.blit(text_surface, (self.status_rect.x + 10, self.status_rect.centery - 6))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            new_w = max(MIN_WIDTH, event.w)
            new_h = max(MIN_HEIGHT, event.h)
            self.screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
            self.layout()
            self.settings.set("window_width", new_w)
            self.settings.set("window_height", new_h)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            if self.mic_medallion.is_clicked(pos):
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
            OrnateDrawer.draw_starry_background(self.screen, w, h, self.time_offset)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status_bar()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        self.stt.cleanup()
        close_ollama()
        pygame.quit()
        sys.exit()

# === POINT D'ENTRÉE ===
if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
