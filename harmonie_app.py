"""
Harmonie - Interface Principle Pygame v4
Mystical Fantasy RPG AI Assistant — Avec assets générés (gemmes, nébuleuses, etc.)
"""
import pygame
import sys
import math
import time
import threading
import re
from ui.mystical_theme import Colors, Fonts, OrnateDrawer
from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager

# === CONFIGURATION ===
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
MIN_WIDTH = 800
MIN_HEIGHT = 600
FPS = 60

# Thème de gemmes (amethyst ou sapphire)
GEM_THEME = "amethyst"  # Changez en "sapphire" pour la version bleue
NEBULA_THEME = "violet"  # Changez en "blue" pour la version bleue

# === CLASSES D'ÉLÉMENTS UI ===

class Medallion:
    def __init__(self, center, radius, color, icon_text="", callback=None, gem_color="sapphire"):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.callback = callback
        self.gem_color = gem_color
        self.hovered = False
        self.font = Fonts.get_font(16, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_medallion_v3(surface, self.center, self.radius, self.color, 
                                       gem_color=self.gem_color, glow=True)
        if self.icon_text:
            text_shadow = self.font.render(self.icon_text, True, (0, 0, 0))
            text = self.font.render(self.icon_text, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=self.center)
            surface.blit(text_shadow, text_rect.move(1, 1))
            surface.blit(text, text_rect)
    
    def is_clicked(self, pos):
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        return dx*dx + dy*dy <= self.radius*self.radius
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class FantasyButton:
    def __init__(self, rect, text, callback=None, with_feather=False):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.with_feather = with_feather
        self.hovered = False
        self.font = Fonts.get_font(13, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button_v3(surface, self.rect, self.text, self.font, 
                                            self.hovered, with_feather=self.with_feather)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    def __init__(self, text, is_user=True, max_width=500):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.font = Fonts.get_font(14)
        self.avatar_radius = 24
        self.padding = 14
        self.links = self._extract_links(text)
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
            if test_width > self.max_width - 2*self.padding:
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
        self.links_height = len(self.links) * 18 if self.links else 0
        self.width = min(self.max_width, max(self.font.size(line)[0] for line in lines) + 2*self.padding)
        self.height = self.text_height + 2*self.padding + self.links_height
    
    def draw(self, surface, x, y):
        if self.is_user:
            bubble_x = x - self.width
            avatar_x = x - self.width - self.avatar_radius*2 - 15
        else:
            bubble_x = x + self.avatar_radius*2 + 15
            avatar_x = x
        
        bubble_rect = pygame.Rect(bubble_x, y, self.width, self.height)
        
        # Avatar
        avatar_center = (avatar_x + self.avatar_radius, y + self.avatar_radius)
        avatar_color = Colors.AVATAR_USER if self.is_user else Colors.AVATAR_HARMONIE
        gem_color = "sapphire" if self.is_user else "amethyst"
        OrnateDrawer.draw_medallion_v3(surface, avatar_center, self.avatar_radius, avatar_color, 
                                       gem_color=gem_color, glow=True)
        
        # Icône avatar
        icon_font = Fonts.get_font(14, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_surface = icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_surface, icon_rect)
        
        # Bulle
        OrnateDrawer.draw_chat_bubble_v3(surface, bubble_rect, self.is_user, self.lines, self.font, self.padding)
        
        # Liens
        if self.links:
            link_y = y + self.padding + self.text_height + 5
            link_font = Fonts.get_font(11)
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:35]}{'...' if len(link) > 35 else ''}"
                link_surface = link_font.render(link_text, True, Colors.CRYSTAL_BLUE)
                surface.blit(link_surface, (bubble_x + self.padding, link_y + i*18))
        
        return self.height

# === FENÊTRE PRINCIPALE ===
class HarmonieApp:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie - Mystical Fantasy AI Assistant")
        self.clock = pygame.time.Clock()
        self.running = True
        self.time_offset = 0
        
        # Composants
        self.voice = HarmonieVoice()
        self.conv_mgr = ConversationManager()
        
        # État
        self.messages = []
        self.input_text = ""
        self.input_active = False
        self.mic_active = False
        self.ollama_status = healthcheck()
        
        self._load_history()
        self.layout()
    
    def _load_history(self):
        history = self.conv_mgr.get_messages(limit=10)
        for msg in history:
            is_user = msg["role"] == "user"
            self.messages.append(ChatBubble(msg["content"], is_user=is_user))
        if not self.messages:
            welcome = "Bonjour ! Je suis Harmonie, votre assistante IA mystique. Comment puis-je vous aider aujourd'hui ?"
            self.messages.append(ChatBubble(welcome, is_user=False))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 75)
        self.logo_medallion = Medallion(
            center=(60, 52), radius=22,
            color=Colors.CRYSTAL_BLUE, icon_text="H", gem_color="sapphire"
        )
        
        # Barres de ressources
        bar_width = min(180, w // 5)
        self.mana_bar_rect = pygame.Rect(w - bar_width - 20, 28, bar_width, 22)
        self.energy_bar_rect = pygame.Rect(w - bar_width - 20, 56, bar_width, 22)
        self.mana_value = 75
        self.energy_value = 90
        
        # Sidebar
        sidebar_width = max(140, w // 6)
        self.sidebar_rect = pygame.Rect(15, 100, sidebar_width, h - 220)
        btn_height = 35
        btn_spacing = 6
        self.buttons = [
            FantasyButton(pygame.Rect(25, 115, sidebar_width - 20, btn_height), "Journal"),
            FantasyButton(pygame.Rect(25, 115 + btn_height + btn_spacing, sidebar_width - 20, btn_height), "Sortilèges"),
            FantasyButton(pygame.Rect(25, 115 + 2*(btn_height + btn_spacing), sidebar_width - 20, btn_height), "Lexique"),
            FantasyButton(pygame.Rect(25, 115 + 3*(btn_height + btn_spacing), sidebar_width - 20, btn_height), "Params"),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 25
        chat_width = w - chat_x - 15
        chat_height = h - 220
        self.chat_rect = pygame.Rect(chat_x, 100, chat_width, chat_height)
        
        # Zone de saisie
        input_y = h - 105
        mic_size = 36
        send_width = 75
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - mic_size - send_width - 25, 40)
        self.send_button = FantasyButton(
            pygame.Rect(w - send_width - 20, input_y, send_width, 40),
            "Envoyer", callback=self.send_message, with_feather=True
        )
        self.mic_medallion = Medallion(
            center=(w - send_width - 20 - mic_size//2 - 8, input_y + 20),
            radius=mic_size//2,
            color=Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY,
            icon_text="MIC",
            callback=self.toggle_mic,
            gem_color="sapphire"
        )
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 55, w - 30, 40)
    
    def toggle_mic(self):
        self.mic_active = not self.mic_active
        self.mic_medallion.color = Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY
        if self.mic_active:
            self.voice.speak("Micro activé. Je vous écoute...", add_personality=False)
        else:
            self.voice.speak("Micro désactivé.", add_personality=False)
    
    def send_message(self):
        if not self.input_text.strip():
            return
        
        user_text = self.input_text
        self.input_text = ""
        self.input_active = False
        
        user_bubble = ChatBubble(user_text, is_user=True)
        self.messages.append(user_bubble)
        self.conv_mgr.add_message("user", user_text)
        
        threading.Thread(target=self._ask_ollama, args=(user_text,), daemon=True).start()
    
    def _ask_ollama(self, user_text: str):
        thinking_bubble = ChatBubble("Je réfléchis...", is_user=False)
        self.messages.append(thinking_bubble)
        
        try:
            result = generate(user_text)
            if result["status"] == "ok":
                reply = result["response"]
                elapsed = result.get("elapsed_s", 0)
            else:
                reply = f"Erreur : {result.get('error', 'inconnue')}"
                elapsed = 0
        except Exception as e:
            reply = f"Erreur de connexion : {str(e)}"
            elapsed = 0
        
        if self.messages and self.messages[-1] == thinking_bubble:
            self.messages.pop()
        
        response_bubble = ChatBubble(reply, is_user=False)
        self.messages.append(response_bubble)
        self.conv_mgr.add_message("assistant", reply, {"elapsed_s": elapsed})
        
        self.voice.speak(reply, add_personality=True)
    
    def draw_header(self):
        OrnateDrawer.draw_shadow(self.screen, self.header_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.header_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.header_rect, gem_color=GEM_THEME)
        
        # Titre
        title_font = Fonts.get_font(26, bold=True)
        title_text = title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_shadow = title_font.render("HARMONIE", True, (0, 0, 0))
        title_rect = title_text.get_rect(midleft=(95, 38))
        self.screen.blit(title_shadow, title_rect.move(2, 2))
        self.screen.blit(title_text, title_rect)
        
        # Sous-titre
        subtitle_font = Fonts.get_font(11)
        subtitle_text = subtitle_font.render("Mystical Fantasy AI Assistant", True, Colors.TEXT_SECONDARY)
        subtitle_rect = subtitle_text.get_rect(midleft=(95, 62))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        self.logo_medallion.draw(self.screen)
        
        # Barres
        OrnateDrawer.draw_resource_bar_v3(
            self.screen, self.mana_bar_rect, self.mana_value, 100,
            Colors.MANA_BAR, Colors.MANA_BAR_LIGHT, Colors.MANA_BAR_BG, f"Mana: {self.mana_value}"
        )
        OrnateDrawer.draw_resource_bar_v3(
            self.screen, self.energy_bar_rect, self.energy_value, 100,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_LIGHT, Colors.ENERGY_BAR_BG, f"Énergie: {self.energy_value}"
        )
    
    def draw_sidebar(self):
        OrnateDrawer.draw_shadow(self.screen, self.sidebar_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.sidebar_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.sidebar_rect, gem_color=GEM_THEME)
        OrnateDrawer.draw_side_borders(self.screen, self.sidebar_rect, gem_color=GEM_THEME)
        
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        OrnateDrawer.draw_shadow(self.screen, self.chat_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.chat_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.chat_rect, gem_color=GEM_THEME)
        OrnateDrawer.draw_side_borders(self.screen, self.chat_rect, gem_color=GEM_THEME)
        
        y_offset = self.chat_rect.y + 18
        x_start = self.chat_rect.x + 50
        x_end = self.chat_rect.right - 50
        max_y = self.chat_rect.bottom - 18
        
        for msg in self.messages[-8:]:
            if y_offset > max_y - 90:
                break
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 18
    
    def draw_input(self):
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        OrnateDrawer.draw_shadow(self.screen, self.input_rect, offset=3, alpha=80, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.input_rect, 
                                        input_bg, Colors.BUTTON_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.input_rect, gem_color=GEM_THEME)
        
        label_font = Fonts.get_font(13)
        if self.input_text:
            text_surface = label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 12, self.input_rect.centery - 8))
        elif not self.input_active:
            placeholder = label_font.render("Écrivez votre message...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 12, self.input_rect.centery - 8))
        
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 12 + text_width
            else:
                cursor_x = self.input_rect.x + 12
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 8), 
                           (cursor_x, self.input_rect.bottom - 8), 2)
        
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        OrnateDrawer.draw_shadow(self.screen, self.status_rect, offset=2, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.status_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.status_rect, gem_color=GEM_THEME)
        
        ollama_text = "Ollama: OK" if self.ollama_status.get("status") == "ok" else "Ollama: ERREUR"
        status_text = f"Harmonie | {ollama_text} | {len(self.messages)} messages"
        label_font = Fonts.get_font(11)
        text_surface = label_font.render(status_text, True, Colors.TEXT_GLOW)
        self.screen.blit(text_surface, (self.status_rect.x + 12, self.status_rect.centery - 7))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            new_w = max(MIN_WIDTH, event.w)
            new_h = max(MIN_HEIGHT, event.h)
            self.screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
            self.layout()
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            if self.mic_medallion.is_clicked(pos):
                self.toggle_mic()
            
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
            OrnateDrawer.draw_starry_background_v3(self.screen, w, h, self.time_offset, nebula_color=NEBULA_THEME)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status_bar()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        close_ollama()
        pygame.quit()
        sys.exit()

# === POINT D'ENTRÉE ===
if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
