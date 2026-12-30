"""
Harmonie - Interface Principle Pygame v3
Mystical Fantasy RPG AI Assistant — Version complète et intégrée
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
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

# === CLASSES D'ÉLÉMENTS UI ===

class Medallion:
    """Médaillon circulaire interactif sophistiqué"""
    def __init__(self, center, radius, color, icon_text="", tooltip="", callback=None):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.tooltip = tooltip
        self.callback = callback
        self.hovered = False
        self.font = Fonts.get_font(18, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_medallion_v2(surface, self.center, self.radius, self.color, glow=True)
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
    """Bouton thématisé fantasy sophistiqué"""
    def __init__(self, rect, text, callback=None):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.hovered = False
        self.font = Fonts.get_font(14, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button_v2(surface, self.rect, self.text, self.font, self.hovered)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    """Bulle de chat sophistiquée avec support liens"""
    def __init__(self, text, is_user=True, max_width=500):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.font = Fonts.get_font(15)
        self.avatar_radius = 26
        self.padding = 16
        self.links = self._extract_links(text)
        self.calculate_size()
    
    def _extract_links(self, text):
        """Extrait les URLs du texte"""
        urls = re.findall(r'https?://\S+', text)
        return urls
    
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
        self.line_height = self.font.get_height() + 5
        self.text_height = len(lines) * self.line_height
        # Ajouter hauteur pour les liens
        self.links_height = len(self.links) * 20 if self.links else 0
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
        OrnateDrawer.draw_medallion_v2(surface, avatar_center, self.avatar_radius, avatar_color, glow=True)
        
        # Icône avatar
        avatar_icon_font = Fonts.get_font(16, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_surface = avatar_icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_surface, icon_rect)
        
        # Bulle
        OrnateDrawer.draw_chat_bubble_v2(surface, bubble_rect, self.is_user, self.lines, self.font, self.padding)
        
        # Liens cliquables
        if self.links:
            link_y = y + self.padding + self.text_height + 5
            link_font = Fonts.get_font(12)
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:40]}{'...' if len(link) > 40 else ''}"
                link_surface = link_font.render(link_text, True, Colors.CRYSTAL_BLUE)
                surface.blit(link_surface, (bubble_x + self.padding, link_y + i*20))
        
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
        self.is_recording = False
        self.ollama_status = healthcheck()
        
        # Charger historique
        self._load_history()
        
        # Layout
        self.layout()
    
    def _load_history(self):
        """Charge l'historique de conversation"""
        history = self.conv_mgr.get_messages(limit=10)
        for msg in history:
            is_user = msg["role"] == "user"
            self.messages.append(ChatBubble(msg["content"], is_user=is_user))
        if not self.messages:
            welcome = "Bonjour ! Je suis Harmonie, votre assistante IA mystique. Comment puis-je vous aider aujourd'hui ?"
            self.messages.append(ChatBubble(welcome, is_user=False))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        """Calcule le layout en fonction de la taille de la fenêtre"""
        w, h = self.screen.get_size()
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 80)
        self.logo_medallion = Medallion(
            center=(65, 55), radius=25,
            color=Colors.CRYSTAL_BLUE, icon_text="H"
        )
        
        # Barres de ressources (à droite du header)
        bar_width = min(200, w // 5)
        self.mana_bar_rect = pygame.Rect(w - bar_width - 25, 30, bar_width, 25)
        self.energy_bar_rect = pygame.Rect(w - bar_width - 25, 62, bar_width, 25)
        self.mana_value = 75
        self.energy_value = 90
        
        # Sidebar
        sidebar_width = max(150, w // 6)
        self.sidebar_rect = pygame.Rect(15, 105, sidebar_width, h - 230)
        btn_height = 38
        btn_spacing = 8
        self.buttons = [
            FantasyButton(pygame.Rect(25, 120, sidebar_width - 20, btn_height), "Journal"),
            FantasyButton(pygame.Rect(25, 120 + btn_height + btn_spacing, sidebar_width - 20, btn_height), "Sortilèges"),
            FantasyButton(pygame.Rect(25, 120 + 2*(btn_height + btn_spacing), sidebar_width - 20, btn_height), "Lexique"),
            FantasyButton(pygame.Rect(25, 120 + 3*(btn_height + btn_spacing), sidebar_width - 20, btn_height), "Params"),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 30
        chat_width = w - chat_x - 20
        chat_height = h - 230
        self.chat_rect = pygame.Rect(chat_x, 105, chat_width, chat_height)
        
        # Zone de saisie (en bas)
        input_y = h - 115
        mic_size = 40
        send_width = 80
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - mic_size - send_width - 30, 45)
        self.send_button = FantasyButton(
            pygame.Rect(w - send_width - 25, input_y, send_width, 45),
            "Envoyer", callback=self.send_message
        )
        self.mic_medallion = Medallion(
            center=(w - send_width - 25 - mic_size//2 - 10, input_y + 22),
            radius=mic_size//2,
            color=Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY,
            icon_text="MIC",
            callback=self.toggle_mic
        )
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 60, w - 30, 45)
    
    def toggle_mic(self):
        """Active/désactive le micro"""
        self.mic_active = not self.mic_active
        self.mic_medallion.color = Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY
        if self.mic_active:
            self.voice.speak("Micro activé. Je vous écoute...", add_personality=False)
        else:
            self.voice.speak("Micro désactivé.", add_personality=False)
    
    def send_message(self):
        """Envoie le message à Ollama et reçoit la réponse"""
        if not self.input_text.strip():
            return
        
        user_text = self.input_text
        self.input_text = ""
        self.input_active = False
        
        # Ajouter message utilisateur
        user_bubble = ChatBubble(user_text, is_user=True)
        self.messages.append(user_bubble)
        self.conv_mgr.add_message("user", user_text)
        
        # Appel Ollama dans un thread pour ne pas bloquer l'UI
        threading.Thread(target=self._ask_ollama, args=(user_text,), daemon=True).start()
    
    def _ask_ollama(self, user_text: str):
        """Appelle Ollama dans un thread séparé"""
        # Afficher "en train de réfléchir..."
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
        
        # Remplacer le bubble "réflexion" par la vraie réponse
        if self.messages and self.messages[-1] == thinking_bubble:
            self.messages.pop()
        
        response_bubble = ChatBubble(reply, is_user=False)
        self.messages.append(response_bubble)
        self.conv_mgr.add_message("assistant", reply, {"elapsed_s": elapsed})
        
        # Parler la réponse
        self.voice.speak(reply, add_personality=True)
    
    def draw_header(self):
        OrnateDrawer.draw_shadow(self.screen, self.header_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.header_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.header_rect, Colors.MYSTIC_GOLD, 3)
        
        # Titre
        title_font = Fonts.get_font(28, bold=True)
        title_text = title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_shadow = title_font.render("HARMONIE", True, (0, 0, 0))
        title_rect = title_text.get_rect(midleft=(105, 42))
        self.screen.blit(title_shadow, title_rect.move(2, 2))
        self.screen.blit(title_text, title_rect)
        
        # Sous-titre
        subtitle_font = Fonts.get_font(12)
        subtitle_text = subtitle_font.render("Mystical Fantasy AI Assistant", True, Colors.TEXT_SECONDARY)
        subtitle_rect = subtitle_text.get_rect(midleft=(105, 68))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # Logo
        self.logo_medallion.draw(self.screen)
        
        # Barres de ressources
        OrnateDrawer.draw_resource_bar_v2(
            self.screen, self.mana_bar_rect, self.mana_value, 100,
            Colors.MANA_BAR, Colors.MANA_BAR_LIGHT, Colors.MANA_BAR_BG,
            f"Mana: {self.mana_value}"
        )
        OrnateDrawer.draw_resource_bar_v2(
            self.screen, self.energy_bar_rect, self.energy_value, 100,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_LIGHT, Colors.ENERGY_BAR_BG,
            f"Énergie: {self.energy_value}"
        )
    
    def draw_sidebar(self):
        OrnateDrawer.draw_shadow(self.screen, self.sidebar_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.sidebar_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.sidebar_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        OrnateDrawer.draw_shadow(self.screen, self.chat_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.chat_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.chat_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Messages (derniers 8)
        y_offset = self.chat_rect.y + 20
        x_start = self.chat_rect.x + 55
        x_end = self.chat_rect.right - 55
        max_y = self.chat_rect.bottom - 20
        
        for msg in self.messages[-8:]:
            if y_offset > max_y - 100:
                break
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 20
    
    def draw_input(self):
        # Zone de saisie
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        OrnateDrawer.draw_shadow(self.screen, self.input_rect, offset=3, alpha=80, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.input_rect, 
                                        input_bg, Colors.BUTTON_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.input_rect, Colors.MYSTIC_GOLD, 2)
        
        # Texte
        label_font = Fonts.get_font(14)
        if self.input_text:
            text_surface = label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 15, self.input_rect.centery - 9))
        elif not self.input_active:
            placeholder = label_font.render("Écrivez votre message...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 15, self.input_rect.centery - 9))
        
        # Curseur
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 15 + text_width
            else:
                cursor_x = self.input_rect.x + 15
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 10), 
                           (cursor_x, self.input_rect.bottom - 10), 2)
        
        # Boutons
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        OrnateDrawer.draw_shadow(self.screen, self.status_rect, offset=2, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.status_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.status_rect, Colors.MYSTIC_GOLD_DARK, 1)
        
        ollama_text = "Ollama: OK" if self.ollama_status.get("status") == "ok" else "Ollama: ERREUR"
        status_text = f"✦ Harmonie | {ollama_text} | {len(self.messages)} messages"
        label_font = Fonts.get_font(12)
        text_surface = label_font.render(status_text, True, Colors.TEXT_GLOW)
        self.screen.blit(text_surface, (self.status_rect.x + 15, self.status_rect.centery - 8))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            new_w = max(MIN_WIDTH, event.w)
            new_h = max(MIN_HEIGHT, event.h)
            self.screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
            self.layout()
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            # Boutons sidebar
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            # Bouton envoyer
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            # Micro
            if self.mic_medallion.is_clicked(pos):
                self.toggle_mic()
            
            # Liens dans les bulles
            for msg in self.messages:
                if msg.links:
                    # Calculer la position des liens (approximative)
                    pass  # TODO: implémenter clic sur liens
            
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
            
            # Rafraîchir statut Ollama périodiquement
            if int(self.time_offset) % 30 == 0:
                self.ollama_status = healthcheck()
            
            # Dessiner
            OrnateDrawer.draw_starry_background_v2(self.screen, *self.screen.get_size(), self.time_offset)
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
