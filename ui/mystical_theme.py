"""
Harmonie - Système de Thèmes Double
Thème A : Dark Glassmorphism (sombre, verre dépoli)
Thème B : Light Editorial (clair, minimaliste)
"""
import pygame
import math
import os
from pathlib import Path

ASSETS_DIR = Path(__file__).parent.parent / "assets"

# === PALETTES DE THÈMES ===

class ThemeA:
    """Thème A : Dark Glassmorphism"""
    name = "Dark Glassmorphism"
    
    # Fonds
    BG = (10, 10, 15)
    PANEL = (25, 25, 35, 180)  # Semi-transparent pour glassmorphism
    SIDEBAR = (20, 20, 30, 200)
    
    # Accents
    ACCENT = (139, 92, 246)  # Violet
    ACCENT_LIGHT = (167, 139, 250)
    
    # Texte
    TEXT = (255, 255, 255)
    TEXT_DIM = (156, 163, 175)
    TEXT_GOLD = (255, 215, 100)
    
    # UI
    BUTTON_BG = (40, 40, 55)
    BUTTON_HOVER = (55, 55, 75)
    BUTTON_PRIMARY = (139, 92, 246)  # Bouton Valider violet
    
    # Barres
    MANA = (100, 180, 255)
    MANA_BG = (40, 50, 70)
    ENERGY = (255, 100, 100)
    ENERGY_BG = (70, 40, 40)
    
    # Avatars
    AVATAR_H = (139, 92, 246)  # Violet
    AVATAR_U = (100, 150, 255)  # Bleu
    AVATAR_ONLINE = (34, 197, 94)  # Vert
    
    # Bordures
    BORDER = (60, 60, 80)
    BORDER_LIGHT = (80, 80, 100)
    
    # Coins arrondis
    RADIUS_WINDOW = 12
    RADIUS_PANEL = 8
    RADIUS_BUTTON = 6
    RADIUS_BUBBLE = 12

class ThemeB:
    """Thème B : Light Editorial Minimalism"""
    name = "Light Editorial"
    
    # Fonds
    BG = (250, 250, 252)
    PANEL = (255, 255, 255)
    SIDEBAR = (248, 248, 250)
    
    # Accents
    ACCENT = (37, 99, 235)  # Bleu
    ACCENT_LIGHT = (59, 130, 246)
    
    # Texte
    TEXT = (17, 24, 39)
    TEXT_DIM = (107, 114, 128)
    TEXT_GOLD = (217, 119, 6)  # Orange foncé pour contraste
    
    # UI
    BUTTON_BG = (243, 244, 246)
    BUTTON_HOVER = (229, 231, 235)
    BUTTON_PRIMARY = (37, 99, 235)  # Bouton Valider bleu
    
    # Barres
    MANA = (37, 99, 235)
    MANA_BG = (219, 234, 254)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (254, 226, 226)
    
    # Avatars
    AVATAR_H = (37, 99, 235)  # Bleu
    AVATAR_U = (107, 114, 128)  # Gris
    AVATAR_ONLINE = (34, 197, 94)  # Vert
    
    # Bordures
    BORDER = (229, 231, 235)
    BORDER_LIGHT = (243, 244, 246)
    
    # Coins arrondis
    RADIUS_WINDOW = 12
    RADIUS_PANEL = 8
    RADIUS_BUTTON = 6
    RADIUS_BUBBLE = 12

# === FONCTIONS DE DESSIN ===

class ThemeDrawer:
    """Dessin adapté au thème actif"""
    
    @staticmethod
    def get_theme(theme_name: str):
        if theme_name == "A":
            return ThemeA
        return ThemeB
    
    @staticmethod
    def panel(surface, rect, theme, radius=None):
        """Dessine un panneau avec le thème actif"""
        if radius is None:
            radius = theme.RADIUS_PANEL
        
        # Fond avec alpha pour glassmorphism (thème A)
        if hasattr(theme, 'PANEL') and len(theme.PANEL) == 4:
            panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(panel_surf, theme.PANEL, panel_surf.get_rect(), border_radius=radius)
            surface.blit(panel_surf, (rect.x, rect.y))
        else:
            pygame.draw.rect(surface, theme.PANEL, rect, border_radius=radius)
        
        # Bordure
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=radius)
    
    @staticmethod
    def sidebar_item(surface, rect, icon_text, label, theme, active=False, font=None):
        """Dessine un item de sidebar avec icône et label"""
        if font is None:
            font = Fonts.get(12)
        
        # Icône (cercle ou carré selon le thème)
        icon_size = 28
        icon_rect = pygame.Rect(rect.x + (rect.width - icon_size) // 2, rect.y + 5, icon_size, icon_size)
        
        if theme.name == "Dark Glassmorphism":
            # Thème A : icône dans cercle
            pygame.draw.circle(surface, theme.BUTTON_BG, icon_rect.center, icon_size // 2)
            pygame.draw.circle(surface, theme.BORDER, icon_rect.center, icon_size // 2, 1)
        else:
            # Thème B : icône dans carré arrondi
            pygame.draw.rect(surface, theme.BUTTON_BG, icon_rect, border_radius=4)
        
        # Texte de l'icône (emoji ou lettre)
        icon_font = Fonts.get(14)
        icon_surf = icon_font.render(icon_text, True, theme.TEXT)
        surface.blit(icon_surf, icon_surf.get_rect(center=icon_rect.center))
        
        # Label
        label_surf = font.render(label, True, theme.TEXT if active else theme.TEXT_DIM)
        label_rect = label_surf.get_rect(midtop=(rect.centerx, rect.y + icon_size + 8))
        surface.blit(label_surf, label_rect)
    
    @staticmethod
    def message_bubble(surface, x, y, text, is_user, theme, font, max_width=500):
        """
        Message avec bulle arrondie selon le thème
        """
        # Wrapper le texte
        words = text.split(' ')
        lines = []
        current = []
        for word in words:
            test = ' '.join(current + [word])
            if font.size(test)[0] > max_width - 60:
                if current:
                    lines.append(' '.join(current))
                    current = [word]
                else:
                    lines.append(word)
            else:
                current.append(word)
        if current:
            lines.append(' '.join(current))
        
        # Calculer la taille de la bulle
        line_h = font.get_height() + 2
        text_h = len(lines) * line_h
        bubble_pad = 12
        bubble_w = min(max_width, max(font.size(l)[0] for l in lines) + 2 * bubble_pad + 40)
        bubble_h = text_h + 2 * bubble_pad
        
        # Position de la bulle
        avatar_size = 32
        if is_user:
            bubble_x = x - bubble_w
            avatar_x = x - bubble_w - avatar_size - 10
        else:
            bubble_x = x + avatar_size + 10
            avatar_x = x
        
        bubble_rect = pygame.Rect(bubble_x, y, bubble_w, bubble_h)
        
        # Avatar
        avatar_center = (avatar_x + avatar_size // 2, y + avatar_size // 2)
        avatar_color = theme.AVATAR_U if is_user else theme.AVATAR_H
        pygame.draw.circle(surface, avatar_color, avatar_center, avatar_size // 2)
        
        # Point en ligne pour Harmonie (thème A)
        if not is_user and theme.name == "Dark Glassmorphism":
            online_pos = (avatar_center[0] + avatar_size // 3, avatar_center[1] + avatar_size // 3)
            pygame.draw.circle(surface, theme.AVATAR_ONLINE, online_pos, 4)
        
        # Lettre dans l'avatar
        id_font = Fonts.get(14, bold=True)
        id_char = "U" if is_user else "H"
        id_surf = id_font.render(id_char, True, (255, 255, 255))
        surface.blit(id_surf, id_surf.get_rect(center=avatar_center))
        
        # Bulle
        if theme.name == "Dark Glassmorphism":
            # Thème A : bulle grise semi-transparente
            bubble_surf = pygame.Surface((bubble_w, bubble_h), pygame.SRCALPHA)
            pygame.draw.rect(bubble_surf, (50, 50, 65, 200), bubble_surf.get_rect(), border_radius=theme.RADIUS_BUBBLE)
            surface.blit(bubble_surf, (bubble_x, y))
            text_color = theme.TEXT
        else:
            # Thème B : bulle blanche avec ombre légère
            # Ombre
            shadow_rect = bubble_rect.move(2, 2)
            shadow_surf = pygame.Surface((bubble_w, bubble_h), pygame.SRCALPHA)
            pygame.draw.rect(shadow_surf, (0, 0, 0, 30), shadow_surf.get_rect(), border_radius=theme.RADIUS_BUBBLE)
            surface.blit(shadow_surf, (shadow_rect.x, shadow_rect.y))
            # Bulle blanche
            pygame.draw.rect(surface, (255, 255, 255), bubble_rect, border_radius=theme.RADIUS_BUBBLE)
            pygame.draw.rect(surface, theme.BORDER, bubble_rect, 1, border_radius=theme.RADIUS_BUBBLE)
            text_color = theme.TEXT
        
        # Texte dans la bulle
        text_y = y + bubble_pad
        for line in lines:
            line_surf = font.render(line, True, text_color)
            surface.blit(line_surf, (bubble_x + bubble_pad, text_y))
            text_y += line_h
        
        return bubble_h + 15  # Hauteur + espace
    
    @staticmethod
    def input_area(surface, rect, theme, placeholder="Écrivez votre message...", text="", active=False):
        """Dessine la zone de saisie"""
        # Fond
        if theme.name == "Dark Glassmorphism":
            input_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(input_surf, (40, 40, 55, 200), input_surf.get_rect(), border_radius=theme.RADIUS_PANEL)
            surface.blit(input_surf, (rect.x, rect.y))
        else:
            pygame.draw.rect(surface, (255, 255, 255), rect, border_radius=theme.RADIUS_PANEL)
        
        # Bordure
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS_PANEL)
        
        # Texte ou placeholder
        font = Fonts.get(14)
        if text:
            t = font.render(text, True, theme.TEXT)
            surface.blit(t, (rect.x + 12, rect.centery - 8))
        else:
            p = font.render(placeholder, True, theme.TEXT_DIM)
            surface.blit(p, (rect.x + 12, rect.centery - 8))
    
    @staticmethod
    def primary_button(surface, rect, text, theme, font=None):
        """Dessine un bouton principal (Valider)"""
        if font is None:
            font = Fonts.get(13, bold=True)
        pygame.draw.rect(surface, theme.BUTTON_PRIMARY, rect, border_radius=theme.RADIUS_BUTTON)
        t = font.render(text, True, (255, 255, 255))
        surface.blit(t, t.get_rect(center=rect.center))
    
    @staticmethod
    def secondary_button(surface, rect, text, theme, font=None, icon=None):
        """Dessine un bouton secondaire"""
        if font is None:
            font = Fonts.get(12)
        pygame.draw.rect(surface, theme.BUTTON_BG, rect, border_radius=theme.RADIUS_BUTTON)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS_BUTTON)
        t = font.render(text, True, theme.TEXT)
        surface.blit(t, t.get_rect(center=rect.center))
    
    @staticmethod
    def background(surface, width, height, theme, time_offset=0):
        """Dessine le fond selon le thème"""
        if theme.name == "Dark Glassmorphism":
            # Dégradé sombre
            for y in range(0, height, 2):
                ratio = y / height
                r = int(10 + ratio * 8)
                g = int(10 + ratio * 5)
                b = int(15 + ratio * 12)
                pygame.draw.rect(surface, (r, g, b), (0, y, width, 2))
            
            # Étoiles discrètes
            import random
            random.seed(42)
            for _ in range(30):
                x = random.randint(0, width)
                y = random.randint(0, height)
                b = 40 + int(30 * math.sin(time_offset + x * 0.02))
                b = max(20, min(80, b))
                pygame.draw.circle(surface, (b, b, b + 15), (x, y), 1)
        else:
            # Thème B : fond clair avec grille discrète
            pygame.draw.rect(surface, theme.BG, (0, 0, width, height))
            
            # Grille légère
            grid_color = (240, 240, 245)
            for x in range(0, width, 40):
                pygame.draw.line(surface, grid_color, (x, 0), (x, height), 1)
            for y in range(0, height, 40):
                pygame.draw.line(surface, grid_color, (0, y), (width, y), 1)

# === POLICES ===

class Fonts:
    _cache = {}
    
    @staticmethod
    def get(size: int, bold: bool = False):
        key = (size, bold)
        if key in Fonts._cache:
            return Fonts._cache[key]
        font = pygame.font.Font(None, size)
        if bold:
            font.set_bold(True)
        Fonts._cache[key] = font
        return font
