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
    """Thème A : Dark Glassmorphism — selon spécification utilisateur"""
    name = "Dark Glassmorphism"
    
    # Fonds (spécification : #0F131A à #161B26 avec dégradé radial)
    BG_DARK = (15, 19, 26)      # #0F131A
    BG_LIGHT = (22, 27, 38)     # #161B26
    
    # Panneaux semi-transparents (rgba(255, 255, 255, 0.04))
    PANEL = (255, 255, 255, 10)  # ~0.04 alpha
    SIDEBAR = (255, 255, 255, 15)
    
    # Accents
    ACCENT = (59, 130, 246)  # #3B82F6 bleu/indigo vibrant
    ACCENT_LIGHT = (96, 165, 250)
    
    # Texte
    TEXT = (255, 255, 255)
    TEXT_DIM = (148, 163, 184)  # slate-400
    TEXT_GOLD = (255, 215, 100)
    
    # UI
    BUTTON_BG = (255, 255, 255, 8)  # Très léger
    BUTTON_HOVER = (255, 255, 255, 15)
    BUTTON_PRIMARY = (59, 130, 246)  # #3B82F6
    
    # Barres
    MANA = (59, 130, 246)
    MANA_BG = (30, 41, 59)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (69, 26, 26)
    
    # Avatars
    AVATAR_H = (59, 130, 246)
    AVATAR_U = (148, 163, 184)
    AVATAR_ONLINE = (34, 197, 94)
    
    # Bordures fines (rgba(255, 255, 255, 0.08))
    BORDER = (255, 255, 255, 20)  # ~0.08 alpha
    BORDER_LIGHT = (255, 255, 255, 30)
    
    # Coins arrondis
    RADIUS_WINDOW = 12
    RADIUS_PANEL = 8
    RADIUS_BUTTON = 6
    RADIUS_BUBBLE = 12
    
    # Iconographie filaire (stroke 1.5px)
    ICON_STROKE = 1.5

class ThemeB:
    """Thème B : Light Editorial — selon spécification utilisateur"""
    name = "Light Editorial"
    
    # Fonds (spécification : #F8FAFC avec micro-grille)
    BG = (248, 250, 252)  # #F8FAFC
    PANEL = (255, 255, 255)
    SIDEBAR = (255, 255, 255)
    
    # Accents
    ACCENT = (59, 130, 246)  # #3B82F6
    ACCENT_LIGHT = (96, 165, 250)
    
    # Texte
    TEXT = (15, 23, 42)  # slate-900
    TEXT_DIM = (100, 116, 139)  # slate-500
    TEXT_GOLD = (217, 119, 6)
    
    # UI
    BUTTON_BG = (241, 245, 249)  # slate-100
    BUTTON_HOVER = (226, 232, 240)  # slate-200
    BUTTON_PRIMARY = (59, 130, 246)  # #3B82F6
    
    # Barres
    MANA = (59, 130, 246)
    MANA_BG = (219, 234, 254)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (254, 226, 226)
    
    # Avatars
    AVATAR_H = (59, 130, 246)
    AVATAR_U = (100, 116, 139)
    AVATAR_ONLINE = (34, 197, 94)
    
    # Bordures fines (#E2E8F0)
    BORDER = (226, 232, 240)  # #E2E8F0 slate-200
    BORDER_LIGHT = (241, 245, 249)  # slate-100
    
    # Coins arrondis
    RADIUS_WINDOW = 12
    RADIUS_PANEL = 8
    RADIUS_BUTTON = 6
    RADIUS_BUBBLE = 12
    
    # Iconographie filaire (stroke 1.5px)
    ICON_STROKE = 1.5
    
    # Micro-grille (#E2E8F0 très léger)
    GRID_COLOR = (241, 245, 249)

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
        """Dessine un panneau avec micro-borders (pilier 2)"""
        if radius is None:
            radius = theme.RADIUS_PANEL
        
        # Fond semi-transparent pour glassmorphism (thème A)
        if theme.name == "Dark Glassmorphism":
            panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(panel_surf, theme.PANEL, panel_surf.get_rect(), border_radius=radius)
            surface.blit(panel_surf, (rect.x, rect.y))
        else:
            pygame.draw.rect(surface, theme.PANEL, rect, border_radius=radius)
        
        # Micro-bordure 1px (pilier 2)
        border_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(border_surf, theme.BORDER, border_surf.get_rect(), 1, border_radius=radius)
        surface.blit(border_surf, (rect.x, rect.y))
    
    @staticmethod
    def sidebar_item(surface, rect, icon_text, label, theme, active=False, font=None):
        """Dessine un item de sidebar avec iconographie filaire (pilier 4)"""
        if font is None:
            font = Fonts.get(12)
        
        # Icône filaire (stroke 1.5px)
        icon_size = 28
        icon_rect = pygame.Rect(rect.x + (rect.width - icon_size) // 2, rect.y + 5, icon_size, icon_size)
        
        if theme.name == "Dark Glassmorphism":
            # Cercle filaire
            pygame.draw.circle(surface, theme.BUTTON_BG, icon_rect.center, icon_size // 2)
            pygame.draw.circle(surface, theme.BORDER_LIGHT, icon_rect.center, icon_size // 2, 1)
        else:
            # Carré filaire arrondi
            pygame.draw.rect(surface, theme.BUTTON_BG, icon_rect, border_radius=4)
            pygame.draw.rect(surface, theme.BORDER, icon_rect, 1, border_radius=4)
        
        # Texte de l'icône
        icon_font = Fonts.get(14)
        icon_surf = icon_font.render(icon_text, True, theme.TEXT if active else theme.TEXT_DIM)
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
        """Dessine le fond selon le pilier 1 (profondeur et calques)"""
        if theme.name == "Dark Glassmorphism":
            # Dégradé radial : #0F131A (centre) → #161B26 (bords)
            cx, cy = width // 2, height // 2
            max_dist = math.sqrt(cx**2 + cy**2)
            
            for y in range(0, height, 2):
                for x in range(0, width, 2):
                    dist = math.sqrt((x - cx)**2 + (y - cy)**2)
                    ratio = min(1.0, dist / max_dist)
                    r = int(theme.BG_DARK[0] * (1 - ratio) + theme.BG_LIGHT[0] * ratio)
                    g = int(theme.BG_DARK[1] * (1 - ratio) + theme.BG_LIGHT[1] * ratio)
                    b = int(theme.BG_DARK[2] * (1 - ratio) + theme.BG_LIGHT[2] * ratio)
                    pygame.draw.rect(surface, (r, g, b), (x, y, 2, 2))
            
            # Étoiles très discrètes
            import random
            random.seed(42)
            for _ in range(20):
                x = random.randint(0, width)
                y = random.randint(0, height)
                b = 30 + int(20 * math.sin(time_offset + x * 0.02))
                b = max(15, min(60, b))
                pygame.draw.circle(surface, (b, b, b + 10), (x, y), 1)
        else:
            # Thème B : fond #F8FAFC avec micro-grille géométrique (pilier 1)
            pygame.draw.rect(surface, theme.BG, (0, 0, width, height))
            
            # Micro-grille très subtile (lignes 1px peu contrastées)
            grid = theme.GRID_COLOR
            grid_spacing = 32
            for x in range(0, width, grid_spacing):
                pygame.draw.line(surface, grid, (x, 0), (x, height), 1)
            for y in range(0, height, grid_spacing):
                pygame.draw.line(surface, grid, (0, y), (width, y), 1)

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
