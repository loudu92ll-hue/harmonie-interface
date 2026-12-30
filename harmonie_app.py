"""
Harmonie - Interface Principle Pygame v2
Mystical Fantasy RPG AI Assistant — Version sophistiquée
"""
import pygame
import sys
import math
import time
from ui.mystical_theme import Colors, Fonts, OrnateDrawer

# === CONFIGURATION ===
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
FPS = 60

# === CLASSES D'ÉLÉMENTS UI ===

class Medallion:
    """Médaillon circulaire interactif sophistiqué"""
    def __init__(self, center, radius, color, icon_text="", tooltip=""):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.tooltip = tooltip
        self.hovered = False
        self.font = Fonts.get_font(20, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_medallion_v2(surface, self.center, self.radius, self.color, glow=True)
        if self.icon_text:
            # Ombre du texte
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
        self.font = Fonts.get_font(16, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button_v2(surface, self.rect, self.text, self.font, self.hovered)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    """Bulle de chat sophistiquée"""
    def __init__(self, text, is_user=True, max_width=500):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.font = Fonts.get_font(16)
        self.avatar_radius = 28
        self.padding = 18
        self.calculate_size()
    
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
        self.line_height = self.font.get_height() + 6
        self.text_height = len(lines) * self.line_height
        self.width = min(self.max_width, max(self.font.size(line)[0] for line in lines) + 2*self.padding)
        self.height = self.text_height + 2*self.padding
    
    def draw(self, surface, x, y):
        if self.is_user:
            bubble_x = x - self.width
            avatar_x = x - self.width - self.avatar_radius*2 - 15
        else:
            bubble_x = x + self.avatar_radius*2 + 15
            avatar_x = x
        
        bubble_rect = pygame.Rect(bubble_x, y, self.width, self.height)
        
        # Avatar sophistiqué
        avatar_center = (avatar_x + self.avatar_radius, y + self.avatar_radius)
        avatar_color = Colors.AVATAR_USER if self.is_user else Colors.AVATAR_HARMONIE
        OrnateDrawer.draw_medallion_v2(surface, avatar_center, self.avatar_radius, avatar_color, glow=True)
        
        # Icône dans l'avatar
        avatar_icon_font = Fonts.get_font(18, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_shadow = avatar_icon_font.render(icon_char, True, (0, 0, 0))
        icon_surface = avatar_icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_shadow, icon_rect.move(1, 1))
        surface.blit(icon_surface, icon_rect)
        
        # Bulle sophistiquée
        OrnateDrawer.draw_chat_bubble_v2(surface, bubble_rect, self.is_user, self.lines, self.font, self.padding)
        
        return self.height

# === FENÊTRE PRINCIPALE ===
class HarmonieApp:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Harmonie - Mystical Fantasy AI Assistant")
        self.clock = pygame.time.Clock()
        self.running = True
        self.time_offset = 0
        
        # Polices
        self.title_font = Fonts.get_font(32, bold=True)
        self.subtitle_font = Fonts.get_font(14)
        self.label_font = Fonts.get_font(16, bold=True)
        
        # Éléments UI
        self.setup_ui()
        
        # Chat
        self.messages = [
            ChatBubble("Bonjour ! Je suis Harmonie, votre assistant IA mystique. Comment puis-je vous aider aujourd'hui ?", is_user=False),
        ]
        self.input_text = ""
        self.input_active = False
        
    def setup_ui(self):
        # Header
        self.header_rect = pygame.Rect(20, 20, WINDOW_WIDTH - 40, 85)
        
        # Logo à gauche
        self.logo_medallion = Medallion(
            center=(75, 62),
            radius=28,
            color=Colors.CRYSTAL_BLUE,
            icon_text="H",
            tooltip="Harmonie"
        )
        
        # Barres de ressources à droite
        self.mana_bar_rect = pygame.Rect(WINDOW_WIDTH - 280, 35, 240, 28)
        self.mana_value = 75
        self.mana_max = 100
        
        self.energy_bar_rect = pygame.Rect(WINDOW_WIDTH - 280, 72, 240, 28)
        self.energy_value = 90
        self.energy_max = 100
        
        # Boutons de navigation
        self.buttons = [
            FantasyButton(pygame.Rect(30, 135, 175, 42), "Journal de Quêtes"),
            FantasyButton(pygame.Rect(30, 187, 175, 42), "Sortilèges"),
            FantasyButton(pygame.Rect(30, 239, 175, 42), "Lexique"),
            FantasyButton(pygame.Rect(30, 291, 175, 42), "Paramètres"),
        ]
        
        # Zone de chat
        self.chat_rect = pygame.Rect(225, 125, WINDOW_WIDTH - 255, 510)
        
        # Zone de saisie
        self.input_rect = pygame.Rect(225, 650, WINDOW_WIDTH - 355, 48)
        self.send_button = FantasyButton(pygame.Rect(WINDOW_WIDTH - 115, 650, 95, 48), "Envoyer")
        
        # Micro
        self.mic_medallion = Medallion(
            center=(WINDOW_WIDTH - 55, 674),
            radius=22,
            color=Colors.ENERGY_BAR,
            icon_text="MIC",
            tooltip="Micro"
        )
        self.mic_active = False
    
    def draw_header(self):
        # Ombre du header
        OrnateDrawer.draw_shadow(self.screen, self.header_rect, offset=4, alpha=100, border_radius=15)
        
        # Fond avec dégradé
        OrnateDrawer.draw_gradient_rect(self.screen, self.header_rect, Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical")
        pygame.draw.rect(self.screen, self.header_rect, border_radius=15)
        
        # Bordure ornée
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.header_rect, Colors.MYSTIC_GOLD, 3)
        
        # Titre avec ombre et glow
        title_text = self.title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_shadow = self.title_font.render("HARMONIE", True, (0, 0, 0))
        title_rect = title_text.get_rect(midleft=(125, 48))
        self.screen.blit(title_shadow, title_rect.move(2, 2))
        self.screen.blit(title_text, title_rect)
        
        # Sous-titre
        subtitle_text = self.subtitle_font.render("Mystical Fantasy AI Assistant", True, Colors.TEXT_SECONDARY)
        subtitle_rect = subtitle_text.get_rect(midleft=(125, 78))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # Logo
        self.logo_medallion.draw(self.screen)
        
        # Barres de ressources
        OrnateDrawer.draw_resource_bar_v2(
            self.screen, self.mana_bar_rect,
            self.mana_value, self.mana_max,
            Colors.MANA_BAR, Colors.MANA_BAR_LIGHT, Colors.MANA_BAR_BG,
            f"Mana: {self.mana_value}/{self.mana_max}"
        )
        OrnateDrawer.draw_resource_bar_v2(
            self.screen, self.energy_bar_rect,
            self.energy_value, self.energy_max,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_LIGHT, Colors.ENERGY_BAR_BG,
            f"Énergie: {self.energy_value}/{self.energy_max}"
        )
    
    def draw_sidebar(self):
        sidebar_rect = pygame.Rect(20, 120, 195, 600)
        
        # Ombre
        OrnateDrawer.draw_shadow(self.screen, sidebar_rect, offset=4, alpha=100, border_radius=15)
        
        # Fond avec dégradé
        OrnateDrawer.draw_gradient_rect(self.screen, sidebar_rect, Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical")
        pygame.draw.rect(self.screen, sidebar_rect, border_radius=15)
        
        # Bordure
        OrnateDrawer.draw_ornate_border_v2(self.screen, sidebar_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Boutons
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        # Ombre
        OrnateDrawer.draw_shadow(self.screen, self.chat_rect, offset=4, alpha=100, border_radius=15)
        
        # Fond avec dégradé
        OrnateDrawer.draw_gradient_rect(self.screen, self.chat_rect, Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical")
        pygame.draw.rect(self.screen, self.chat_rect, border_radius=15)
        
        # Bordure
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.chat_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Messages
        y_offset = self.chat_rect.y + 25
        x_start = self.chat_rect.x + 60
        x_end = self.chat_rect.right - 60
        
        for msg in self.messages[-5:]:
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 25
            if y_offset > self.chat_rect.bottom - 100:
                break
    
    def draw_input(self):
        # Zone de saisie avec ombre
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        OrnateDrawer.draw_shadow(self.screen, self.input_rect, offset=3, alpha=80, border_radius=10)
        
        OrnateDrawer.draw_gradient_rect(self.screen, self.input_rect, input_bg, Colors.BUTTON_BG, "vertical")
        pygame.draw.rect(self.screen, self.input_rect, border_radius=10)
        OrnateDrawer.draw_ornate_border_v2(self.screen, self.input_rect, Colors.MYSTIC_GOLD, 2)
        
        # Texte d'input
        if self.input_text:
            text_surface = self.label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 18, self.input_rect.centery - 10))
        elif not self.input_active:
            placeholder = self.label_font.render("Écrivez votre message...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 18, self.input_rect.centery - 10))
        
        # Curseur clignotant
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = self.label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 18 + text_width
            else:
                cursor_x = self.input_rect.x + 18
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 12), 
                           (cursor_x, self.input_rect.bottom - 12), 2)
        
        # Bouton Envoyer
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        
        # Micro
        self.mic_medallion.color = Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        status_rect = pygame.Rect(20, WINDOW_HEIGHT - 48, WINDOW_WIDTH - 40, 38)
        
        OrnateDrawer.draw_shadow(self.screen, status_rect, offset=2, alpha=60, border_radius=10)
        
        OrnateDrawer.draw_gradient_rect(self.screen, status_rect, Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical")
        pygame.draw.rect(self.screen, status_rect, border_radius=10)
        OrnateDrawer.draw_ornate_border_v2(self.screen, status_rect, Colors.MYSTIC_GOLD_DARK, 1)
        
        status_text = self.label_font.render(
            "✦ Harmonie en ligne | Ollama connecté | Prêt à vous aider",
            True, Colors.TEXT_GLOW
        )
        status_shadow = self.label_font.render(
            "✦ Harmonie en ligne | Ollama connecté | Prêt à vous aider",
            True, (0, 0, 0)
        )
        self.screen.blit(status_shadow, (status_rect.x + 16, status_rect.centery - 9))
        self.screen.blit(status_text, (status_rect.x + 15, status_rect.centery - 10))
    
    def handle_input(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            if self.mic_medallion.is_clicked(pos):
                self.mic_active = not self.mic_active
            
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
    
    def send_message(self):
        if self.input_text.strip():
            self.messages.append(ChatBubble(self.input_text, is_user=True))
            
            responses = [
                "Je comprends votre demande. Laissez-moi consulter mes sortilèges...",
                "Excellente question ! Permettez-moi de canaliser mon énergie arcanique...",
                "Je sens une réponse dans les étoiles... Un instant...",
                "Votre requête résonne avec ma magie intérieure. Voici ma réponse...",
            ]
            import random
            reply = random.choice(responses)
            self.messages.append(ChatBubble(reply, is_user=False))
            
            self.input_text = ""
            self.input_active = False
    
    def run(self):
        while self.running:
            self.time_offset += 0.016
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.handle_input(event)
            
            # Dessiner
            OrnateDrawer.draw_starry_background_v2(self.screen, WINDOW_WIDTH, WINDOW_HEIGHT, self.time_offset)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status_bar()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

# === POINT D'ENTRÉE ===
if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
