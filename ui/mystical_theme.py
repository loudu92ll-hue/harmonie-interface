"""
Harmonie - Mystical Fantasy Theme v3
Utilise les assets générés (gemmes, nébuleuses, constellations, etc.)
"""
import pygame
import math
import os
from pathlib import Path

# Chemin des assets
ASSETS_DIR = Path(__file__).parent.parent / "assets"

# === PALETTE DE COULEURS ===

class Colors:
    # Fonds
    BG_DEEP = (10, 5, 25)
    BG_MID = (25, 15, 50)
    BG_LIGHT = (40, 25, 70)
    
    # Accents
    CRYSTAL_BLUE = (100, 180, 255)
    CRYSTAL_BLUE_DARK = (60, 120, 200)
    CRYSTAL_GLOW = (150, 200, 255)
    ARCANE_PURPLE = (180, 100, 255)
    ARCANE_PURPLE_DARK = (120, 60, 180)
    MYSTIC_GOLD = (255, 215, 100)
    MYSTIC_GOLD_DARK = (200, 160, 50)
    MYSTIC_GOLD_LIGHT = (255, 235, 150)
    
    # Gemmes
    GEM_AMETHYST = (150, 50, 200)
    GEM_SAPPHIRE = (50, 100, 200)
    
    # Texte
    TEXT_PRIMARY = (240, 240, 255)
    TEXT_SECONDARY = (180, 180, 220)
    TEXT_GOLD = (255, 215, 100)
    TEXT_GLOW = (200, 220, 255)
    
    # UI
    SHADOW = (0, 0, 0, 100)
    PANEL_BG = (20, 12, 40)
    PANEL_BG_LIGHT = (35, 20, 60)
    BUTTON_BG = (40, 25, 70)
    BUTTON_BG_LIGHT = (60, 40, 100)
    BUTTON_HOVER = (80, 50, 120)
    BUTTON_ACTIVE = (100, 70, 150)
    
    # Bordures
    BORDER_ORNATE = (255, 215, 100)
    BORDER_ORNATE_DARK = (150, 120, 40)
    
    # Barres
    MANA_BAR = (100, 180, 255)
    MANA_BAR_LIGHT = (150, 210, 255)
    MANA_BAR_BG = (30, 50, 80)
    ENERGY_BAR = (255, 100, 100)
    ENERGY_BAR_LIGHT = (255, 150, 150)
    ENERGY_BAR_BG = (80, 30, 30)
    
    # Avatars
    AVATAR_USER = (100, 150, 255)
    AVATAR_HARMONIE = (255, 150, 100)

# === CHARGEMENT DES ASSETS ===

class Assets:
    """Charge et met en cache les assets PNG avec redimensionnement"""
    _cache = {}
    
    # Tailles par défaut (réduites pour ne pas envahir l'interface)
    DEFAULT_SIZES = {
        "gem": 20,
        "corner": 40,
        "feather": 40,
        "constellation": 200,
    }
    
    @staticmethod
    def load(name: str, target_size: int = None) -> pygame.Surface:
        """Charge une image PNG et la redimensionne si target_size est specsifié"""
        cache_key = f"{name}_{target_size}"
        if cache_key in Assets._cache:
            return Assets._cache[cache_key]
        
        path = ASSETS_DIR / name
        if path.exists():
            try:
                img = pygame.image.load(str(path))
                img = img.convert_alpha()
                
                if target_size:
                    w, h = img.get_size()
                    if w > target_size or h > target_size:
                        scale = target_size / max(w, h)
                        new_w = int(w * scale)
                        new_h = int(h * scale)
                        img = pygame.transform.smoothscale(img, (new_w, new_h))
                
                Assets._cache[cache_key] = img
                return img
            except Exception as e:
                print(f"Erreur chargement {name}: {e}")
        return None
    
    @staticmethod
    def get_gem(color: str = "amethyst") -> pygame.Surface:
        return Assets.load(f"gem_{color}.png", target_size=Assets.DEFAULT_SIZES["gem"])
    
    @staticmethod
    def get_nebula(color: str = "violet") -> pygame.Surface:
        return Assets.load(f"nebula_{color}.png")
    
    @staticmethod
    def get_constellation(idx: int = 1) -> pygame.Surface:
        return Assets.load(f"constellation_{idx}.png", target_size=Assets.DEFAULT_SIZES["constellation"])
    
    @staticmethod
    def get_feather() -> pygame.Surface:
        return Assets.load("feather.png", target_size=Assets.DEFAULT_SIZES["feather"])
    
    @staticmethod
    def get_corner(gem_color: str = "amethyst") -> pygame.Surface:
        return Assets.load(f"corner_{gem_color}.png", target_size=Assets.DEFAULT_SIZES["corner"])
    
    @staticmethod
    def get_side_border(gem_color: str = "amethyst") -> pygame.Surface:
        color_name = "violet" if gem_color == "amethyst" else "blue"
        return Assets.load(f"side_border_{color_name}.png")

# === FONCTIONS DE DESSIN ===

class OrnateDrawer:
    """Dessine les éléments ornés avec les assets"""
    
    @staticmethod
    def draw_gradient_rect(surface, rect, color1, color2, direction="vertical", border_radius=0):
        """Rectangle avec dégradé"""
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
    def draw_shadow(surface, rect, offset=4, alpha=100, border_radius=0):
        """Ombre portée"""
        shadow_surface = pygame.Surface((rect.width + offset*2, rect.height + offset*2), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (*Colors.SHADOW[:3], alpha), 
                        pygame.Rect(offset, offset, rect.width, rect.height), border_radius=border_radius)
        surface.blit(shadow_surface, (rect.x - offset, rect.y - offset))
    
    @staticmethod
    def draw_glow(surface, center, radius, color, intensity=100):
        """Effet de lueur"""
        for i in range(intensity, 0, -10):
            alpha = int(255 * (i / intensity) * 0.3)
            glow_radius = radius + (intensity - i) // 2
            glow_surface = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*color[:3], alpha), (glow_radius, glow_radius), glow_radius)
            surface.blit(glow_surface, (center[0] - glow_radius, center[1] - glow_radius))
    
    @staticmethod
    def draw_ornate_border_v3(surface, rect, gem_color="amethyst", show_gems=True, double_frame=True):
        """Bordure ornée avec double cadre et gemmes aux coins"""
        # Ombre
        OrnateDrawer.draw_shadow(surface, rect, offset=3, alpha=80, border_radius=8)
        
        if double_frame:
            # Bordure extérieure
            pygame.draw.rect(surface, Colors.BORDER_ORNATE_DARK, rect, 2, border_radius=8)
            # Espace (ligne intérieure fine)
            middle = rect.inflate(-8, -8)
            pygame.draw.rect(surface, Colors.BORDER_ORNATE, middle, 1, border_radius=6)
            # Bordure intérieure
            inner = rect.inflate(-12, -12)
            pygame.draw.rect(surface, Colors.BORDER_ORNATE_DARK, inner, 2, border_radius=4)
        else:
            # Bordure simple
            pygame.draw.rect(surface, Colors.BORDER_ORNATE_DARK, rect, 3, border_radius=8)
            inner = rect.inflate(-5, -5)
            pygame.draw.rect(surface, Colors.BORDER_ORNATE, inner, 1, border_radius=6)
        
        if not show_gems:
            return
        
        # Coins avec motifs ornés (petits)
        corner_img = Assets.get_corner(gem_color)
        if corner_img:
            cs = corner_img.get_width()
            offset = cs // 3
            # Coin haut-gauche
            surface.blit(corner_img, (rect.left - offset, rect.top - offset))
            # Coin haut-droit
            flipped = pygame.transform.flip(corner_img, True, False)
            surface.blit(flipped, (rect.right - cs + offset, rect.top - offset))
            # Coin bas-gauche
            flipped = pygame.transform.flip(corner_img, False, True)
            surface.blit(flipped, (rect.left - offset, rect.bottom - cs + offset))
            # Coin bas-droit
            flipped = pygame.transform.flip(corner_img, True, True)
            surface.blit(flipped, (rect.right - cs + offset, rect.bottom - cs + offset))
    
    @staticmethod
    def draw_medallion_v3(surface, center, radius, color, gem_color="sapphire", glow=True):
        """Médaillon avec gemme centrale"""
        x, y = center
        
        if glow:
            OrnateDrawer.draw_glow(surface, center, radius, color, intensity=60)
        
        # Ombre
        pygame.draw.circle(surface, (0, 0, 0, 80), (x + 3, y + 3), radius + 8)
        
        # Anneaux
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD_DARK, center, radius + 8, 4)
        pygame.draw.circle(surface, color, center, radius + 4)
        pygame.draw.circle(surface, Colors.BG_DEEP, center, radius)
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD, center, radius - 6, 2)
        
        # Gemme centrale
        gem = Assets.get_gem(gem_color)
        if gem:
            gs = gem.get_width()
            surface.blit(gem, (x - gs//2, y - gs//2))
        
        # Points décoratifs
        for i in range(8):
            angle = i * math.pi / 4
            px = x + (radius + 12) * math.cos(angle)
            py = y + (radius + 12) * math.sin(angle)
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD_DARK, (int(px), int(py)), 4)
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD_LIGHT, (int(px), int(py)), 2)
    
    @staticmethod
    def draw_resource_bar_v3(surface, rect, value, max_value, bar_color, bar_color_light, bg_color, label=""):
        """Barre de ressource avec formes ornées aux extrémités"""
        OrnateDrawer.draw_shadow(surface, rect, offset=2, alpha=60, border_radius=6)
        
        # Fond
        OrnateDrawer.draw_gradient_rect(surface, rect, bg_color, tuple(c // 2 for c in bg_color), 
                                        "vertical", border_radius=6)
        
        # Remplissage
        if max_value > 0:
            fill_width = int((rect.width - 4) * (value / max_value))
            if fill_width > 0:
                fill_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, rect.height - 4)
                OrnateDrawer.draw_gradient_rect(surface, fill_rect, bar_color_light, bar_color, 
                                                "horizontal", border_radius=4)
                
                # Brillance
                highlight = pygame.Surface((fill_width, 6), pygame.SRCALPHA)
                pygame.draw.rect(highlight, (255, 255, 255, 80), highlight.get_rect(), border_radius=3)
                surface.blit(highlight, (rect.x + 2, rect.y + 2))
        
        # Bordures
        pygame.draw.rect(surface, Colors.MYSTIC_GOLD_DARK, rect, 2, border_radius=6)
        inner = rect.inflate(-4, -4)
        pygame.draw.rect(surface, Colors.MYSTIC_GOLD, inner, 1, border_radius=4)
        
        # Label
        if label:
            font = Fonts.get_font(12, bold=True)
            text_shadow = font.render(label, True, (0, 0, 0))
            text = font.render(label, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=rect.center)
            surface.blit(text_shadow, text_rect.move(1, 1))
            surface.blit(text, text_rect)
    
    @staticmethod
    def draw_fantasy_button_v3(surface, rect, text, font, hovered=False, active=False, with_feather=False):
        """Bouton fantasy avec plume optionnelle"""
        if active:
            bg1, bg2 = Colors.BUTTON_ACTIVE, Colors.BUTTON_HOVER
        elif hovered:
            bg1, bg2 = Colors.BUTTON_HOVER, Colors.BUTTON_BG_LIGHT
        else:
            bg1, bg2 = Colors.BUTTON_BG, Colors.BUTTON_BG_LIGHT
        
        OrnateDrawer.draw_shadow(surface, rect, offset=3, alpha=80, border_radius=10)
        OrnateDrawer.draw_gradient_rect(surface, rect, bg1, bg2, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v3(surface, rect, gem_color="amethyst")
        
        # Plume (pour le bouton Envoyer)
        if with_feather:
            feather = Assets.get_feather()
            if feather:
                fs = feather.get_width()
                surface.blit(feather, (rect.right - fs - 5, rect.centery - fs//2))
        
        # Texte
        text_shadow = font.render(text, True, (0, 0, 0))
        text_surface = font.render(text, True, Colors.TEXT_GOLD)
        text_rect = text_surface.get_rect(center=rect.center)
        if with_feather:
            text_rect.x -= 15  # Décaler pour la plume
        surface.blit(text_shadow, text_rect.move(1, 1))
        surface.blit(text_surface, text_rect)
    
    @staticmethod
    def draw_chat_bubble_v3(surface, rect, is_user, text_lines, font, padding=15):
        """Bulle de chat avec gemmes"""
        if is_user:
            c1, c2 = (50, 70, 120), (30, 50, 100)
            gem_color = "sapphire"
        else:
            c1, c2 = (70, 50, 100), (50, 30, 80)
            gem_color = "amethyst"
        
        OrnateDrawer.draw_shadow(surface, rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(surface, rect, c1, c2, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(surface, rect, gem_color=gem_color)
        
        # Queue
        queue_y = rect.y + 25
        if is_user:
            queue_points = [(rect.right - 5, queue_y), (rect.right + 20, queue_y + 15), (rect.right - 5, queue_y + 30)]
        else:
            queue_points = [(rect.left + 5, queue_y), (rect.left - 20, queue_y + 15), (rect.left + 5, queue_y + 30)]
        pygame.draw.polygon(surface, c2, queue_points)
        pygame.draw.polygon(surface, Colors.MYSTIC_GOLD, queue_points, 2)
        
        # Texte
        text_y = rect.y + padding
        for line in text_lines:
            text_shadow = font.render(line, True, (0, 0, 0))
            text_surface = font.render(line, True, Colors.TEXT_PRIMARY)
            surface.blit(text_shadow, (rect.x + padding + 1, text_y + 1))
            surface.blit(text_surface, (rect.x + padding, text_y))
            text_y += font.get_height() + 4
    
    @staticmethod
    def draw_side_borders(surface, rect, gem_color="amethyst", enabled=False):
        """Bordures latérales ornées (désactivées par défaut)"""
        if not enabled:
            return
        side_img = Assets.get_side_border(gem_color)
        if side_img:
            sh = side_img.get_height()
            sw = side_img.get_width()
            y = rect.top
            while y < rect.bottom:
                surface.blit(side_img, (rect.left - sw//2, y))
                y += sh
            flipped = pygame.transform.flip(side_img, True, False)
            y = rect.top
            while y < rect.bottom:
                surface.blit(flipped, (rect.right - sw//2, y))
                y += sh
    
    @staticmethod
    def draw_starry_background_v3(surface, width, height, time_offset=0, nebula_color="violet"):
        """Fond avec nébuleuse et constellations"""
        # Dégradé de base
        for y in range(0, height, 2):
            ratio = y / height
            r = int(Colors.BG_DEEP[0] + ratio * 15)
            g = int(Colors.BG_DEEP[1] + ratio * 10)
            b = int(Colors.BG_DEEP[2] + ratio * 25)
            pygame.draw.rect(surface, (r, g, b), (0, y, width, 2))
        
        # Nébuleuse
        nebula = Assets.get_nebula(nebula_color)
        if nebula:
            # Redimensionner pour couvrir l'écran
            nw, nh = nebula.get_size()
            scale = max(width / nw, height / nh)
            nebula = pygame.transform.scale(nebula, (int(nw * scale), int(nh * scale)))
            # Centrer
            nx = (width - nebula.get_width()) // 2
            ny = (height - nebula.get_height()) // 2
            surface.blit(nebula, (nx, ny))
        
        # Constellations
        for i in [1, 2]:
            const = Assets.get_constellation(i)
            if const:
                # Position fixe mais avec scintillement
                cx = (width // 3) * i + int(50 * math.sin(time_offset + i))
                cy = (height // 3) * i + int(30 * math.cos(time_offset * 0.7 + i))
                # Alpha pulsant
                alpha = int(150 + 100 * math.sin(time_offset * 2 + i * 2))
                const_copy = const.copy()
                const_copy.set_alpha(max(50, min(255, alpha)))
                surface.blit(const_copy, (cx, cy))
        
        # Étoiles simples
        import random
        random.seed(42)
        for _ in range(100):
            x = random.randint(0, width)
            y = random.randint(0, height)
            brightness = 100 + int(100 * math.sin(time_offset * 2 + x * 0.01 + y * 0.01))
            brightness = max(50, min(255, brightness))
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
