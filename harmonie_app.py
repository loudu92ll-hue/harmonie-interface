"""
Harmonie - Interface Principle Pygame
Mystical Fantasy RPG AI Assistant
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
    """Médaillon circulaire interactif"""
    def __init__(self, center, radius, color, icon_text="", tooltip=""):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.tooltip = tooltip
        self.hovered = False
        self.font = Fonts.get_font(24, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_medallion(surface, self.center, self.radius, self.color)
        if self.icon_text:
            text = self.font.render(self.icon_text, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=self.center)
            surface.blit(text, text_rect)
    
    def is_clicked(self, pos):
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        return dx*dx + dy*dy <= self.radius*self.radius
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class FantasyButton:
    """Bouton thématisé fantasy"""
    def __init__(self, rect, text, callback=None):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.hovered = False
        self.font = Fonts.get_font(20, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button(surface, self.rect, self.text, self.font, self.hovered)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    """Bulle de chat avec queue et avatar"""
    def __init__(self, text, is_user=True, max_width=500):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.font = Fonts.get_font(18)
        self.avatar_radius = 30
        self.padding = 15
        self.calculate_size()
    
    def calculate_size(self):
        # Wrap text
        words = self.text.split(' ')
        lines = []
        current_line = []
        current_width = 0
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            test_width = self.font.size(test_line)[0]
            if test_width > self.max_width - 2*self.padding:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                    current_width = self.font.size(word)[0]
                else:
                    lines.append(word)
            else:
                current_line.append(word)
                current_width = test_width
        if current_line:
            lines.append(' '.join(current_line))
        
        self.lines = lines
        self.line_height = self.font.get_height() + 4
        self.text_height = len(lines) * self.line_height
        self.width = min(self.max_width, max(self.font.size(line)[0] for line in lines) + 2*self.padding)
        self.height = self.text_height + 2*self.padding
    
    def draw(self, surface, x, y):
        if self.is_user:
            bubble_x = x - self.width
            avatar_x = x - self.width - self.avatar_radius*2 - 10
            bubble_color = (40, 60, 100)
            avatar_color = Colors.AVATAR_USER
        else:
            bubble_x = x + self.avatar_radius*2 + 10
            avatar_x = x
            bubble_color = (60, 40, 80)
            avatar_color = Colors.AVATAR_HARMONIE
        
        bubble_rect = pygame.Rect(bubble_x, y, self.width, self.height)
        
        # Avatar (médaillon avec icône)
        avatar_center = (avatar_x + self.avatar_radius, y + self.avatar_radius)
        OrnateDrawer.draw_medallion(surface, avatar_center, self.avatar_radius, avatar_color)
        
        # Icône dans l'avatar
        avatar_icon_font = Fonts.get_font(20, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_surface = avatar_icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_surface, icon_rect)
        
        # Bulle de chat
        pygame.draw.rect(surface, bubble_color, bubble_rect, border_radius=12)
        OrnateDrawer.draw_ornate_border(surface, bubble_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Queue de la bulle
        if self.is_user:
            queue_points = [
                (bubble_rect.right, y + 20),
                (bubble_rect.right + 15, y + 30),
                (bubble_rect.right, y + 40),
            ]
        else:
            queue_points = [
                (bubble_rect.left, y + 20),
                (bubble_rect.left - 15, y + 30),
                (bubble_rect.left, y + 40),
            ]
        pygame.draw.polygon(surface, bubble_color, queue_points)
        
        # Texte (aligné correctement dans la bulle)
        text_y = y + self.padding
        text_x = bubble_x + self.padding
        for line in self.lines:
            text_surface = self.font.render(line, True, Colors.TEXT_PRIMARY)
            surface.blit(text_surface, (text_x, text_y))
            text_y += self.line_height
        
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
        self.title_font = Fonts.get_font(36, bold=True)
        self.subtitle_font = Fonts.get_font(20)
        self.label_font = Fonts.get_font(18, bold=True)
        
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
        self.header_rect = pygame.Rect(20, 20, WINDOW_WIDTH - 40, 80)
        
        # Logo (médaillon à gauche du titre)
        self.logo_medallion = Medallion(
            center=(80, 60),
            radius=30,
            color=Colors.CRYSTAL_BLUE,
            icon_text="H",
            tooltip="Harmonie"
        )
        
        # Barre de ressources (Mana)
        self.mana_bar_rect = pygame.Rect(WINDOW_WIDTH - 300, 40, 250, 30)
        self.mana_value = 75
        self.mana_max = 100
        
        # Barre d'énergie
        self.energy_bar_rect = pygame.Rect(WINDOW_WIDTH - 300, 80, 250, 30)
        self.energy_value = 90
        self.energy_max = 100
        
        # Boutons de navigation (côté gauche)
        self.buttons = [
            FantasyButton(pygame.Rect(30, 130, 180, 45), "Journal de Quêtes"),
            FantasyButton(pygame.Rect(30, 185, 180, 45), "Sortilèges"),
            FantasyButton(pygame.Rect(30, 240, 180, 45), "Lexique"),
            FantasyButton(pygame.Rect(30, 295, 180, 45), "Paramètres"),
        ]
        
        # Zone de chat
        self.chat_rect = pygame.Rect(230, 130, WINDOW_WIDTH - 260, 500)
        
        # Zone de saisie
        self.input_rect = pygame.Rect(230, 650, WINDOW_WIDTH - 360, 50)
        self.send_button = FantasyButton(pygame.Rect(WINDOW_WIDTH - 120, 650, 100, 50), "Envoyer")
        
        # Micro (médaillon)
        self.mic_medallion = Medallion(
            center=(WINDOW_WIDTH - 60, 675),
            radius=25,
            color=Colors.ENERGY_BAR,
            icon_text="MIC",
            tooltip="Micro"
        )
        self.mic_active = False
    
    def draw_header(self):
        # Fond du header
        pygame.draw.rect(self.screen, Colors.PANEL_BG[:3], self.header_rect, border_radius=15)
        OrnateDrawer.draw_ornate_border(self.screen, self.header_rect, Colors.MYSTIC_GOLD, 3)
        
        # Titre (à droite du logo)
        title_text = self.title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_rect = title_text.get_rect(midleft=(130, 45))
        self.screen.blit(title_text, title_rect)
        
        # Sous-titre (plus petit, à droite du logo)
        self.subtitle_font = Fonts.get_font(14)
        subtitle_text = self.subtitle_font.render("Mystical Fantasy AI Assistant", True, Colors.TEXT_SECONDARY)
        subtitle_rect = subtitle_text.get_rect(midleft=(130, 75))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # Logo
        self.logo_medallion.draw(self.screen)
        
        # Barres de ressources
        OrnateDrawer.draw_resource_bar(
            self.screen, self.mana_bar_rect,
            self.mana_value, self.mana_max,
            Colors.MANA_BAR, Colors.MANA_BAR_BG,
            f"Mana: {self.mana_value}/{self.mana_max}"
        )
        OrnateDrawer.draw_resource_bar(
            self.screen, self.energy_bar_rect,
            self.energy_value, self.energy_max,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_BG,
            f"Énergie: {self.energy_value}/{self.energy_max}"
        )
    
    def draw_sidebar(self):
        # Fond de la sidebar
        sidebar_rect = pygame.Rect(20, 120, 200, 600)
        pygame.draw.rect(self.screen, Colors.PANEL_BG[:3], sidebar_rect, border_radius=15)
        OrnateDrawer.draw_ornate_border(self.screen, sidebar_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Boutons
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        # Fond de la zone de chat
        pygame.draw.rect(self.screen, Colors.PANEL_BG[:3], self.chat_rect, border_radius=15)
        OrnateDrawer.draw_ornate_border(self.screen, self.chat_rect, Colors.MYSTIC_GOLD_DARK, 2)
        
        # Messages
        y_offset = self.chat_rect.y + 20
        x_start = self.chat_rect.x + 50
        x_end = self.chat_rect.right - 50
        
        for msg in self.messages[-5:]:  # Derniers 5 messages
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 20
            if y_offset > self.chat_rect.bottom - 100:
                break
    
    def draw_input(self):
        # Zone de saisie
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        pygame.draw.rect(self.screen, input_bg, self.input_rect, border_radius=10)
        OrnateDrawer.draw_ornate_border(self.screen, self.input_rect, Colors.MYSTIC_GOLD, 2)
        
        # Texte d'input
        if self.input_text:
            text_surface = self.label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 15, self.input_rect.centery - 12))
        elif not self.input_active:
            placeholder = self.label_font.render("Écrivez votre message...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 15, self.input_rect.centery - 12))
        
        # Curseur clignotant
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = self.label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 15 + text_width
            else:
                cursor_x = self.input_rect.x + 15
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 10), 
                           (cursor_x, self.input_rect.bottom - 10), 2)
        
        # Bouton Envoyer
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        
        # Micro
        self.mic_medallion.color = Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        # Barre de statut en bas
        status_rect = pygame.Rect(20, WINDOW_HEIGHT - 50, WINDOW_WIDTH - 40, 40)
        pygame.draw.rect(self.screen, Colors.PANEL_BG[:3], status_rect, border_radius=10)
        OrnateDrawer.draw_ornate_border(self.screen, status_rect, Colors.MYSTIC_GOLD_DARK, 1)
        
        status_text = self.label_font.render(
            "✦ Harmonie en ligne | Ollama connecté | Prêt à vous aider",
            True, Colors.TEXT_GLOW
        )
        self.screen.blit(status_text, (status_rect.x + 15, status_rect.centery - 12))
    
    def handle_input(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            # Vérifier les boutons
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            # Bouton Envoyer
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            # Micro
            if self.mic_medallion.is_clicked(pos):
                self.mic_active = not self.mic_active
            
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
    
    def send_message(self):
        if self.input_text.strip():
            # Ajouter message utilisateur
            self.messages.append(ChatBubble(self.input_text, is_user=True))
            
            # Réponse de Harmonie (simulée)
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
            OrnateDrawer.draw_starry_background(self.screen, WINDOW_WIDTH, WINDOW_HEIGHT, self.time_offset)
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
