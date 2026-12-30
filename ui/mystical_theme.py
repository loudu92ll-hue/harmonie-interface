"""
Harmonie - Mystical Fantasy Theme v2
Améliorations : ombres, dégradés, glow, bordures ornées sophistiquées
"""
import pygame
import math

# === PALETTE DE COULEURS MYSTICAL FANTASY v2 ===

class Colors:
    # Fonds avec dégradés
    BG_DEEP = (10, 5, 25)
    BG_MID = (25, 15, 50)
    BG_LIGHT = (40, 25, 70)
    
    # Accents magiques avec variants
    CRYSTAL_BLUE = (100, 180, 255)
    CRYSTAL_BLUE_DARK = (60, 120, 200)
    CRYSTAL_GLOW = (150, 200, 255)
    ARCANE_PURPLE = (180, 100, 255)
    ARCANE_PURPLE_DARK = (120, 60, 180)
    MYSTIC_GOLD = (255, 215, 100)
    MYSTIC_GOLD_DARK = (200, 160, 50)
    MYSTIC_GOLD_LIGHT = (255, 235, 150)
    
    # Texte
    TEXT_PRIMARY = (240, 240, 255)
    TEXT_SECONDARY = (180, 180, 220)
    TEXT_GOLD = (255, 215, 100)
    TEXT_GLOW = (200, 220, 255)
    
    # UI avec ombre
    SHADOW = (0, 0, 0, 100)
    SHADOW_LIGHT = (0, 0, 0, 60)
    PANEL_BG = (20, 12, 40)
    PANEL_BG_LIGHT = (35, 20, 60)
    BUTTON_BG = (40, 25, 70)
    BUTTON_BG_LIGHT = (60, 40, 100)
    BUTTON_HOVER = (80, 50, 120)
    BUTTON_ACTIVE = (100, 70, 150)
    
    # Bordures ornées
    BORDER_ORNATE = (255, 215, 100)
    BORDER_ORNATE_DARK = (150, 120, 40)
    BORDER_INNER = (100, 80, 40)
    
    # Barres de ressources
    MANA_BAR = (100, 180, 255)
    MANA_BAR_LIGHT = (150, 210, 255)
    MANA_BAR_BG = (30, 50, 80)
    ENERGY_BAR = (255, 100, 100)
    ENERGY_BAR_LIGHT = (255, 150, 150)
    ENERGY_BAR_BG = (80, 30, 30)
    
    # Avatars
    AVATAR_USER = (100, 150, 255)
    AVATAR_USER_DARK = (60, 100, 200)
    AVATAR_HARMONIE = (255, 150, 100)
    AVATAR_HARMONIE_DARK = (200, 100, 50)

# === FONCTIONS DE DESSIN AVANCÉES ===

class OrnateDrawer:
    """Dessine les éléments ornés sophistiqués du thème fantasy"""
    
    @staticmethod
    def draw_gradient_rect(surface, rect, color1, color2, direction="vertical", border_radius=0):
        """Dessine un rectangle avec dégradé, supporte les coins arrondis"""
        if border_radius > 0:
            # Dessiner sur une surface temporaire avec mask pour coins arrondis
            temp_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            if direction == "vertical":
                for y in range(rect.height):
                    ratio = y / max(1, rect.height - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(temp_surface, (r, g, b), (0, y), (rect.width, y))
            else:
                for x in range(rect.width):
                    ratio = x / max(1, rect.width - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(temp_surface, (r, g, b), (x, 0), (x, rect.height))
            
            # Mask pour coins arrondis
            mask = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=border_radius)
            temp_surface.blit(mask, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            
            surface.blit(temp_surface, (rect.x, rect.y))
        else:
            if direction == "vertical":
                for y in range(rect.height):
                    ratio = y / max(1, rect.height - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(surface, (r, g, b), 
                                   (rect.x, rect.y + y), 
                                   (rect.right, rect.y + y))
            else:  # horizontal
                for x in range(rect.width):
                    ratio = x / max(1, rect.width - 1)
                    r = int(color1[0] + ratio * (color2[0] - color1[0]))
                    g = int(color1[1] + ratio * (color2[1] - color1[1]))
                    b = int(color1[2] + ratio * (color2[2] - color1[2]))
                    pygame.draw.line(surface, (r, g, b), 
                                   (rect.x + x, rect.y), 
                                   (rect.x + x, rect.bottom))
    
    @staticmethod
    def draw_shadow(surface, rect, offset=4, alpha=100, border_radius=0):
        """Dessine une ombre portée"""
        shadow_rect = pygame.Rect(rect.x + offset, rect.y + offset, rect.width, rect.height)
        shadow_surface = pygame.Surface((rect.width + offset*2, rect.height + offset*2), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (*Colors.SHADOW[:3], alpha), 
                        pygame.Rect(offset, offset, rect.width, rect.height), 
                        border_radius=border_radius)
        surface.blit(shadow_surface, (rect.x - offset, rect.y - offset))
    
    @staticmethod
    def draw_glow(surface, center, radius, color, intensity=100):
        """Dessine un effet de lueur"""
        for i in range(intensity, 0, -10):
            alpha = int(255 * (i / intensity) * 0.3)
            glow_radius = radius + (intensity - i) // 2
            glow_surface = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*color[:3], alpha), 
                             (glow_radius, glow_radius), glow_radius)
            surface.blit(glow_surface, (center[0] - glow_radius, center[1] - glow_radius))
    
    @staticmethod
    def draw_ornate_border_v2(surface, rect, color=Colors.BORDER_ORNATE, thickness=3):
        """Bordure ornée sophistiquée avec double ligne et motifs"""
        # Ombre de la bordure
        OrnateDrawer.draw_shadow(surface, rect, offset=3, alpha=80, border_radius=8)
        
        # Bordure extérieure épaisse
        pygame.draw.rect(surface, Colors.BORDER_ORNATE_DARK, rect, thickness + 2, border_radius=8)
        # Bordure intérieure fine
        inner_rect = rect.inflate(-4, -4)
        pygame.draw.rect(surface, color, inner_rect, thickness, border_radius=6)
        
        # Coins ornés sophistiqués (losanges doubles)
        corner_size = 16
        corners = [
            (rect.left, rect.top),
            (rect.right - corner_size, rect.top),
            (rect.left, rect.bottom - corner_size),
            (rect.right - corner_size, rect.bottom - corner_size),
        ]
        
        for cx, cy in corners:
            # Losange extérieur
            points_outer = [
                (cx + corner_size // 2, cy),
                (cx + corner_size, cy + corner_size // 2),
                (cx + corner_size // 2, cy + corner_size),
                (cx, cy + corner_size // 2),
            ]
            pygame.draw.polygon(surface, Colors.BORDER_ORNATE_DARK, points_outer)
            # Losange intérieur
            inset = 4
            points_inner = [
                (cx + corner_size // 2, cy + inset),
                (cx + corner_size - inset, cy + corner_size // 2),
                (cx + corner_size // 2, cy + corner_size - inset),
                (cx + inset, cy + corner_size // 2),
            ]
            pygame.draw.polygon(surface, color, points_inner)
            # Point central
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD_LIGHT, 
                             (cx + corner_size // 2, cy + corner_size // 2), 3)
    
    @staticmethod
    def draw_medallion_v2(surface, center, radius, color, glow=True):
        """Médaillon sophistiqué avec anneaux multiples et glow"""
        x, y = center
        
        if glow:
            OrnateDrawer.draw_glow(surface, center, radius, color, intensity=60)
        
        # Ombre
        shadow_offset = 3
        pygame.draw.circle(surface, (0, 0, 0, 80), (x + shadow_offset, y + shadow_offset), radius + 6)
        
        # Anneau extérieur épais (or)
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD_DARK, center, radius + 8, 4)
        # Anneau moyen (couleur principale)
        pygame.draw.circle(surface, color, center, radius + 4)
        # Intérieur sombre
        pygame.draw.circle(surface, Colors.BG_DEEP, center, radius)
        # Anneau intérieur décoratif (or fin)
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD, center, radius - 6, 2)
        
        # Points décoratifs autour (8 points)
        for i in range(8):
            angle = i * math.pi / 4
            px = x + (radius + 12) * math.cos(angle)
            py = y + (radius + 12) * math.sin(angle)
            # Point extérieur
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD_DARK, (int(px), int(py)), 4)
            # Point intérieur brillant
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD_LIGHT, (int(px), int(py)), 2)
    
    @staticmethod
    def draw_resource_bar_v2(surface, rect, value, max_value, bar_color, bar_color_light, bg_color, label=""):
        """Barre de ressource sophistiquée avec dégradé et brillance"""
        # Ombre
        OrnateDrawer.draw_shadow(surface, rect, offset=2, alpha=60, border_radius=6)
        
        # Fond avec dégradé (coins arrondis)
        OrnateDrawer.draw_gradient_rect(surface, rect, bg_color, tuple(c // 2 for c in bg_color), "vertical", border_radius=6)
        
        # Remplissage avec dégradé
        if max_value > 0:
            fill_width = int((rect.width - 4) * (value / max_value))
            if fill_width > 0:
                fill_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, rect.height - 4)
                OrnateDrawer.draw_gradient_rect(surface, fill_rect, bar_color_light, bar_color, "horizontal", border_radius=4)
                
                # Effet de brillance en haut
                highlight_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, 6)
                highlight_surface = pygame.Surface((fill_width, 6), pygame.SRCALPHA)
                pygame.draw.rect(highlight_surface, (255, 255, 255, 80), highlight_surface.get_rect(), border_radius=3)
                surface.blit(highlight_surface, (rect.x + 2, rect.y + 2))
        
        # Bordure ornée
        pygame.draw.rect(surface, Colors.MYSTIC_GOLD_DARK, rect, 2, border_radius=6)
        inner_rect = rect.inflate(-4, -4)
        pygame.draw.rect(surface, Colors.MYSTIC_GOLD, inner_rect, 1, border_radius=4)
        
        # Label avec ombre
        if label:
            font = Fonts.get_font(14, bold=True)
            text_shadow = font.render(label, True, (0, 0, 0))
            text = font.render(label, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=(rect.centerx + 1, rect.centery + 1))
            surface.blit(text_shadow, text_rect)
            text_rect = text.get_rect(center=rect.center)
            surface.blit(text, text_rect)
    
    @staticmethod
    def draw_fantasy_button_v2(surface, rect, text, font, hovered=False, active=False):
        """Bouton fantasy sophistiqué avec dégradé et ombre"""
        # Choisir les couleurs
        if active:
            bg1, bg2 = Colors.BUTTON_ACTIVE, Colors.BUTTON_HOVER
        elif hovered:
            bg1, bg2 = Colors.BUTTON_HOVER, Colors.BUTTON_BG_LIGHT
        else:
            bg1, bg2 = Colors.BUTTON_BG, Colors.BUTTON_BG_LIGHT
        
        # Ombre
        OrnateDrawer.draw_shadow(surface, rect, offset=3, alpha=80, border_radius=10)
        
        # Fond avec dégradé (coins arrondis)
        OrnateDrawer.draw_gradient_rect(surface, rect, bg1, bg2, "vertical", border_radius=10)
        
        # Bordure ornée
        OrnateDrawer.draw_ornate_border_v2(surface, rect, Colors.MYSTIC_GOLD, 2)
        
        # Texte avec ombre
        text_shadow = font.render(text, True, (0, 0, 0))
        text_surface = font.render(text, True, Colors.TEXT_GOLD)
        text_rect = text_surface.get_rect(center=rect.center)
        shadow_rect = text_rect.move(1, 1)
        surface.blit(text_shadow, shadow_rect)
        surface.blit(text_surface, text_rect)
    
    @staticmethod
    def draw_chat_bubble_v2(surface, rect, is_user, text_lines, font, padding=15):
        """Bulle de chat sophistiquée avec ombre, queue ornée et texture"""
        if is_user:
            bubble_color1 = (50, 70, 120)
            bubble_color2 = (30, 50, 100)
            border_color = Colors.CRYSTAL_BLUE
        else:
            bubble_color1 = (70, 50, 100)
            bubble_color2 = (50, 30, 80)
            border_color = Colors.ARCANE_PURPLE
        
        # Ombre
        OrnateDrawer.draw_shadow(surface, rect, offset=4, alpha=100, border_radius=15)
        
        # Fond avec dégradé (coins arrondis)
        OrnateDrawer.draw_gradient_rect(surface, rect, bubble_color1, bubble_color2, "vertical", border_radius=15)
        
        # Bordure ornée
        OrnateDrawer.draw_ornate_border_v2(surface, rect, border_color, 2)
        
        # Queue de la bulle (ornée)
        queue_y = rect.y + 25
        if is_user:
            # Queue à droite
            queue_points = [
                (rect.right - 5, queue_y),
                (rect.right + 20, queue_y + 15),
                (rect.right - 5, queue_y + 30),
            ]
        else:
            # Queue à gauche
            queue_points = [
                (rect.left + 5, queue_y),
                (rect.left - 20, queue_y + 15),
                (rect.left + 5, queue_y + 30),
            ]
        pygame.draw.polygon(surface, bubble_color2, queue_points)
        pygame.draw.polygon(surface, border_color, queue_points, 2)
        
        # Texte avec ombre
        text_y = rect.y + padding
        for line in text_lines:
            text_shadow = font.render(line, True, (0, 0, 0))
            text_surface = font.render(line, True, Colors.TEXT_PRIMARY)
            surface.blit(text_shadow, (rect.x + padding + 1, text_y + 1))
            surface.blit(text_surface, (rect.x + padding, text_y))
            text_y += font.get_height() + 4
    
    @staticmethod
    def draw_starry_background_v2(surface, width, height, time_offset=0):
        """Fond étoilé sophistiqué avec nébuleuses et dégradé"""
        # Dégradé de fond radial (plus clair au centre)
        center_x, center_y = width // 2, height // 2
        max_dist = math.sqrt(center_x**2 + center_y**2)
        
        for y in range(0, height, 2):
            for x in range(0, width, 2):
                dist = math.sqrt((x - center_x)**2 + (y - center_y)**2)
                ratio = dist / max_dist
                r = int(Colors.BG_LIGHT[0] * (1 - ratio) + Colors.BG_DEEP[0] * ratio)
                g = int(Colors.BG_LIGHT[1] * (1 - ratio) + Colors.BG_DEEP[1] * ratio)
                b = int(Colors.BG_LIGHT[2] * (1 - ratio) + Colors.BG_DEEP[2] * ratio)
                pygame.draw.rect(surface, (r, g, b), (x, y, 2, 2))
        
        # Étoiles avec scintillement
        import random
        random.seed(42)
        for _ in range(150):
            x = random.randint(0, width)
            y = random.randint(0, height)
            base_brightness = random.randint(100, 255)
            twinkle = int(60 * math.sin(time_offset * 2 + x * 0.01 + y * 0.01))
            brightness = max(50, min(255, base_brightness + twinkle))
            star_color = (brightness, brightness, min(255, brightness + 30))
            size = random.choice([1, 1, 1, 2, 2])
            pygame.draw.circle(surface, star_color, (x, y), size)
        
        # Étoiles brillantes avec croix et glow
        for _ in range(15):
            x = random.randint(50, width - 50)
            y = random.randint(50, height - 50)
            brightness = 200 + int(55 * math.sin(time_offset * 3 + x * 0.02))
            star_color = (brightness, brightness, 255)
            
            # Glow
            OrnateDrawer.draw_glow(surface, (x, y), 8, star_color, intensity=30)
            
            # Croix
            pygame.draw.line(surface, star_color, (x - 6, y), (x + 6, y), 2)
            pygame.draw.line(surface, star_color, (x, y - 6), (x, y + 6), 2)
            pygame.draw.circle(surface, (255, 255, 255), (x, y), 3)

# === POLICES ===
class Fonts:
    _font_cache = {}
    
    @staticmethod
    def get_font(size: int, bold: bool = False, fantasy: bool = False):
        """Retourne une police. fantasy=True essaie une police calligraphique."""
        cache_key = (size, bold, fantasy)
        if cache_key in Fonts._font_cache:
            return Fonts._font_cache[cache_key]
        
        font = pygame.font.Font(None, size)
        if bold:
            font.set_bold(True)
        
        Fonts._font_cache[cache_key] = font
        return font
