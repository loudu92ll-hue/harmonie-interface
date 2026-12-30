"""
Harmonie - Thème épuré et simplifié
Une seule bordure fine, avatars simples, boutons propres
"""
import pygame
import math
import os
from pathlib import Path

ASSETS_DIR = Path(__file__).parent.parent / "assets"

# === PALETTE ÉPURÉE ===

class Colors:
    # Fonds
    BG_DEEP = (15, 10, 30)
    BG_MID = (25, 18, 45)
    PANEL_BG = (20, 15, 40)
    PANEL_BG_LIGHT = (35, 25, 60)
    
    # Accents
    CRYSTAL_BLUE = (100, 180, 255)
    MYSTIC_GOLD = (255, 215, 100)
    MYSTIC_GOLD_DARK = (180, 140, 50)
    
    # Texte
    TEXT_PRIMARY = (240, 240, 255)
    TEXT_SECONDARY = (160, 160, 200)
    TEXT_GOLD = (255, 215, 100)
    
    # UI
    SHADOW = (0, 0, 0, 80)
    BUTTON_BG = (35, 25, 60)
    BUTTON_HOVER = (55, 40, 85)
    BUTTON_ACTIVE = (75, 55, 110)
    
    # Bordure simple
    BORDER = (255, 215, 100)
    BORDER_DARK = (150, 120, 40)
    
    # Barres
    MANA_BAR = (100, 180, 255)
    MANA_BAR_BG = (30, 50, 80)
    ENERGY_BAR = (255, 100, 100)
    ENERGY_BAR_BG = (80, 30, 30)
    
    # Avatars
    AVATAR_USER = (100, 150, 255)
    AVATAR_HARMONIE = (255, 150, 100)

# === CHARGEMENT ASSETS (simplifié) ===

class Assets:
    _cache = {}
    
    @staticmethod
    def load(name: str, target_size: int = None) -> pygame.Surface:
        cache_key = f"{name}_{target_size}"
        if cache_key in Assets._cache:
            return Assets._cache[cache_key]
        
        path = ASSETS_DIR / name
        if path.exists():
            try:
                img = pygame.image.load(str(path)).convert_alpha()
                if target_size:
                    w, h = img.get_size()
                    if w > target_size or h > target_size:
                        scale = target_size / max(w, h)
                        img = pygame.transform.smoothscale(img, (int(w*scale), int(h*scale)))
                Assets._cache[cache_key] = img
                return img
            except:
                pass
        return None

# === FONCTIONS DE DESSIN ÉPURÉES ===

class OrnateDrawer:
    """Dessin épuré : une seule bordure fine, pas de decorations"""
    
    @staticmethod
    def draw_gradient_rect(surface, rect, color1, color2, direction="vertical", border_radius=0):
        """Rectangle avec dégradé simple"""
        if border_radius > 0:
            temp = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            if direction == "vertical":
                for y in range(rect.height):
                    ratio = y / max(1, rect.height - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(temp, (r, g, b), (0, y), (rect.width, y))
            else:
                for x in range(rect.width):
                    ratio = x / max(1, rect.width - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(temp, (r, g, b), (x, 0), (x, rect.height))
            
            mask = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=border_radius)
            temp.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            surface.blit(temp, (rect.x, rect.y))
        else:
            if direction == "vertical":
                for y in range(rect.height):
                    ratio = y / max(1, rect.height - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(surface, (r, g, b), (rect.x, rect.y + y), (rect.right, rect.y + y))
            else:
                for x in range(rect.width):
                    ratio = x / max(1, rect.width - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(surface, (r, g, b), (rect.x + x, rect.y), (rect.x + x, rect.bottom))
    
    @staticmethod
    def draw_shadow(surface, rect, offset=3, alpha=60, border_radius=0):
        """Ombre légère"""
        shadow_surface = pygame.Surface((rect.width + offset*2, rect.height + offset*2), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (*Colors.SHADOW[:3], alpha), 
                        pygame.Rect(offset, offset, rect.width, rect.height), border_radius=border_radius)
        surface.blit(shadow_surface, (rect.x - offset, rect.y - offset))
    
    @staticmethod
    def draw_simple_border(surface, rect, color=Colors.BORDER, thickness=2, border_radius=8):
        """UNE SEULE bordure fine"""
        pygame.draw.rect(surface, color, rect, thickness, border_radius=border_radius)
    
    @staticmethod
    def draw_simple_medallion(surface, center, radius, color):
        """Avatar simple : un cercle avec un anneau fin"""
        # Cercle de fond
        pygame.draw.circle(surface, color, center, radius)
        # Anneau fin doré
        pygame.draw.circle(surface, Colors.BORDER, center, radius, 2)
    
    @staticmethod
    def draw_resource_bar(surface, rect, value, max_value, bar_color, bg_color, label=""):
        """Barre de ressource simple"""
        # Fond
        pygame.draw.rect(surface, bg_color, rect, border_radius=4)
        
        # Remplissage
        if max_value > 0:
            fill_width = int((rect.width - 4) * (value / max_value))
            if fill_width > 0:
                fill_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, rect.height - 4)
                pygame.draw.rect(surface, bar_color, fill_rect, border_radius=2)
        
        # Bordure fine
        pygame.draw.rect(surface, Colors.BORDER_DARK, rect, 1, border_radius=4)
        
        # Label
        if label:
            font = Fonts.get_font(11, bold=True)
            text = font.render(label, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=rect.center)
            surface.blit(text, text_rect)
    
    @staticmethod
    def draw_fantasy_button(surface, rect, text, font, hovered=False, active=False):
        """Bouton simple et propre"""
        if active:
            bg = Colors.BUTTON_ACTIVE
        elif hovered:
            bg = Colors.BUTTON_HOVER
        else:
            bg = Colors.BUTTON_BG
        
        # Ombre légère
        OrnateDrawer.draw_shadow(surface, rect, offset=2, alpha=50, border_radius=6)
        
        # Fond
        pygame.draw.rect(surface, bg, rect, border_radius=6)
        
        # UNE SEULE bordure fine
        pygame.draw.rect(surface, Colors.BORDER, rect, 1, border_radius=6)
        
        # Texte
        text_surface = font.render(text, True, Colors.TEXT_GOLD)
        text_rect = text_surface.get_rect(center=rect.center)
        surface.blit(text_surface, text_rect)
    
    @staticmethod
    def draw_message_card(surface, rect, is_user, text_lines, font, padding=10):
        """Carte de message fine sans bulle — style Nexus"""
        if is_user:
            # Carte utilisateur : alignée à droite, bordure bleue à droite
            bg_color = (30, 40, 60)
            accent_color = Colors.CRYSTAL_BLUE
            border_side = "right"
        else:
            # Carte Harmonie : alignée à gauche, bordure dorée à gauche
            bg_color = (35, 30, 50)
            accent_color = Colors.MYSTIC_GOLD
            border_side = "left"
        
        # Fond semi-transparent
        card_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(card_surface, (*bg_color, 200), card_surface.get_rect(), border_radius=4)
        surface.blit(card_surface, (rect.x, rect.y))
        
        # Bordure colorée sur un seul côté (style widget)
        if border_side == "left":
            pygame.draw.line(surface, accent_color, (rect.x, rect.y), (rect.x, rect.bottom), 3)
        else:
            pygame.draw.line(surface, accent_color, (rect.right, rect.y), (rect.right, rect.bottom), 3)
        
        # Texte
        text_y = rect.y + padding
        for line in text_lines:
            text_surface = font.render(line, True, Colors.TEXT_PRIMARY)
            surface.blit(text_surface, (rect.x + padding, text_y))
            text_y += font.get_height() + 3
    
    @staticmethod
    def draw_message_separator(surface, x1, x2, y, color=Colors.BORDER_DARK):
        """Ligne de séparation fine entre messages"""
        pygame.draw.line(surface, color, (x1, y), (x2, y), 1)
    
    @staticmethod
    def draw_starry_background(surface, width, height, time_offset=0):
        """Fond étoilé léger et épuré"""
        # Dégradé simple
        for y in range(0, height, 2):
            ratio = y / height
            r = int(Colors.BG_DEEP[0] + ratio * 10)
            g = int(Colors.BG_DEEP[1] + ratio * 5)
            b = int(Colors.BG_DEEP[2] + ratio * 20)
            pygame.draw.rect(surface, (r, g, b), (0, y, width, 2))
        
        # Étoiles simples (pas de constellations, pas de nébuleuse)
        import random
        random.seed(42)
        for _ in range(80):
            x = random.randint(0, width)
            y = random.randint(0, height)
            brightness = 80 + int(80 * math.sin(time_offset + x * 0.01 + y * 0.01))
            brightness = max(40, min(200, brightness))
            pygame.draw.circle(surface, (brightness, brightness, 255), (x, y), 1)

# === POLICES ===

class Fonts:
    _cache = {}
    
    @staticmethod
    def get_font(size: int, bold: bool = False):
        key = (size, bold)
        if key in Fonts._cache:
            return Fonts._cache[key]
        font = pygame.font.Font(None, size)
        if bold:
            font.set_bold(True)
        Fonts._cache[key] = font
        return font
