"""
Harmonie - Thème ULTRA-ÉPURÉ
Juste du texte lisible, pas de bulles, pas de cartes, pas de couches
"""
import pygame
import math
import os
from pathlib import Path

ASSETS_DIR = Path(__file__).parent.parent / "assets"

# === PALETTE ULTRA-SIMPLE ===

class Colors:
    # Fonds
    BG = (18, 18, 28)
    PANEL = (25, 25, 38)
    
    # Accents
    GOLD = (255, 215, 100)
    BLUE = (100, 180, 255)
    
    # Texte
    TEXT = (230, 230, 240)
    TEXT_DIM = (150, 150, 170)
    TEXT_GOLD = (255, 215, 100)
    TEXT_BLUE = (100, 180, 255)
    
    # UI
    BUTTON_BG = (35, 35, 50)
    BUTTON_HOVER = (50, 50, 70)
    
    # Barres
    MANA = (100, 180, 255)
    MANA_BG = (40, 50, 70)
    ENERGY = (255, 100, 100)
    ENERGY_BG = (70, 40, 40)
    
    # Avatars
    AVATAR_H = (255, 150, 100)
    AVATAR_U = (100, 150, 255)

# === FONCTIONS ULTRA-SIMPLES ===

class Drawer:
    """Dessin ultra-simple : pas de decorations, juste du texte et des lignes"""
    
    @staticmethod
    def panel(surface, rect, bg=Colors.PANEL, border=Colors.GOLD):
        """Panneau simple : fond + une bordure fine"""
        pygame.draw.rect(surface, bg, rect, border_radius=8)
        pygame.draw.rect(surface, border, rect, 1, border_radius=8)
    
    @staticmethod
    def button(surface, rect, text, font, hovered=False):
        """Bouton simple : fond + bordure + texte"""
        bg = Colors.BUTTON_HOVER if hovered else Colors.BUTTON_BG
        pygame.draw.rect(surface, bg, rect, border_radius=6)
        pygame.draw.rect(surface, Colors.GOLD, rect, 1, border_radius=6)
        text_surf = font.render(text, True, Colors.TEXT_GOLD)
        text_rect = text_surf.get_rect(center=rect.center)
        surface.blit(text_surf, text_rect)
    
    @staticmethod
    def resource_bar(surface, rect, value, max_value, color, bg_color, label=""):
        """Barre de ressource simple"""
        pygame.draw.rect(surface, bg_color, rect, border_radius=3)
        if max_value > 0:
            fill_w = int((rect.width - 4) * (value / max_value))
            if fill_w > 0:
                fill_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_w, rect.height - 4)
                pygame.draw.rect(surface, color, fill_rect, border_radius=2)
        pygame.draw.rect(surface, Colors.GOLD, rect, 1, border_radius=3)
        if label:
            font = Fonts.get(11, bold=True)
            t = font.render(label, True, Colors.TEXT)
            surface.blit(t, t.get_rect(center=rect.center))
    
    @staticmethod
    def message(surface, x, y, text, is_user, font, max_width=600):
        """
        Message ULTRA-SIMPLE :
        - Juste du texte avec une petite lettre d'identification
        - Pas de bulle, pas de carte, pas de bordure
        - Harmonie : texte doré à gauche avec "H"
        - Utilisateur : texte bleu à droite avec "U"
        """
        # Déterminer la couleur et l'alignement
        if is_user:
            color = Colors.TEXT_BLUE
            prefix = "U  "
            # Aligner à droite
            text_width = font.size(text)[0]
            x = x - text_width - 30
        else:
            color = Colors.TEXT_GOLD
            prefix = "H  "
            # Aligner à gauche
            x = x + 30
        
        # Wrapper le texte
        words = text.split(' ')
        lines = []
        current = []
        for word in words:
            test = ' '.join(current + [word])
            if font.size(test)[0] > max_width - 50:
                if current:
                    lines.append(' '.join(current))
                    current = [word]
                else:
                    lines.append(word)
            else:
                current.append(word)
        if current:
            lines.append(' '.join(current))
        
        # Dessiner la lettre d'identification
        id_font = Fonts.get(14, bold=True)
        id_char = "U" if is_user else "H"
        id_color = Colors.AVATAR_U if is_user else Colors.AVATAR_H
        id_surf = id_font.render(id_char, True, id_color)
        id_rect = id_surf.get_rect(topleft=(x, y))
        surface.blit(id_surf, id_rect)
        
        # Dessiner le texte
        text_x = x + 25
        text_y = y
        for line in lines:
            line_surf = font.render(line, True, color)
            surface.blit(line_surf, (text_x, text_y))
            text_y += font.get_height() + 2
        
        return text_y - y + 5  # Hauteur + espace
    
    @staticmethod
    def background(surface, width, height, time_offset=0):
        """Fond ultra-simple : juste un dégradé sombre avec quelques étoiles"""
        # Dégradé vertical simple
        for y in range(0, height, 2):
            ratio = y / height
            r = int(18 + ratio * 8)
            g = int(18 + ratio * 5)
            b = int(28 + ratio * 15)
            pygame.draw.rect(surface, (r, g, b), (0, y, width, 2))
        
        # Quelques étoiles très discrètes
        import random
        random.seed(42)
        for _ in range(40):
            x = random.randint(0, width)
            y = random.randint(0, height)
            b = 60 + int(40 * math.sin(time_offset + x * 0.02))
            b = max(30, min(120, b))
            pygame.draw.circle(surface, (b, b, b + 20), (x, y), 1)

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
