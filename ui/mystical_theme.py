"""
Harmonie - Mystical Fantasy Theme
Couleurs, polices et éléments visuels du thème
"""
import pygame
import math

# === PALETTE DE COULEURS MYSTICAL FANTASY ===

class Colors:
    # Fonds
    BG_DEEP = (10, 5, 25)           # Violet très sombre
    BG_MID = (25, 15, 50)           # Violet sombre
    BG_LIGHT = (40, 25, 70)         # Violet moyen
    
    # Accents magiques
    CRYSTAL_BLUE = (100, 180, 255)  # Bleu cristal
    CRYSTAL_GLOW = (150, 200, 255)  # Bleu lumineux
    ARCANE_PURPLE = (180, 100, 255) # Violet arcanique
    MYSTIC_GOLD = (255, 215, 100)   # Or mystique
    MYSTIC_GOLD_DARK = (200, 160, 50)
    
    # Texte
    TEXT_PRIMARY = (240, 240, 255)  # Blanc légèrement bleuté
    TEXT_SECONDARY = (180, 180, 220) # Gris bleuté
    TEXT_GOLD = (255, 215, 100)     # Or pour titres
    TEXT_GLOW = (200, 220, 255)     # Texte lumineux
    
    # Éléments UI
    BORDER_ORNATE = (255, 215, 100)  # Or pour bordures
    BORDER_DARK = (100, 80, 40)      # Or sombre
    PANEL_BG = (20, 12, 40, 220)     # Fond panneau semi-transparent
    BUTTON_BG = (40, 25, 70)
    BUTTON_HOVER = (60, 40, 100)
    BUTTON_ACTIVE = (80, 50, 120)
    
    # Barres de ressources
    MANA_BAR = (100, 180, 255)
    MANA_BAR_BG = (30, 50, 80)
    ENERGY_BAR = (255, 100, 100)
    ENERGY_BAR_BG = (80, 30, 30)
    HEALTH_BAR = (100, 255, 100)
    HEALTH_BAR_BG = (30, 80, 30)
    
    # Avatars
    AVATAR_USER = (100, 150, 255)
    AVATAR_HARMONIE = (255, 150, 100)

# === POLICES ===
class Fonts:
    @staticmethod
    def get_font(size: int, bold: bool = False):
        """Retourne une police fantasy. Utilise une police système si disponible."""
        # Essayer d'abord une police fantasy, puis fallback
        fantasy_fonts = [
            "Cinzel",           # Police fantasy élégante
            "Uncial Antiqua",   # Police celtique
            "IM Fell English",  # Police ancienne
            "Georgia",          # Fallback serif élégant
            "Times New Roman",  # Fallback final
        ]
        
        for font_name in fantasy_fonts:
            try:
                font = pygame.font.Font(None, size)
                # pygame.font.Font ne prend pas de nom, on utilise le système
                break
            except:
                continue
        
        # Fallback sur la police par défaut de pygame
        font = pygame.font.Font(None, size)
        if bold:
            font.set_bold(True)
        return font

# === FONCTIONS DE DESSIN ===

class OrnateDrawer:
    """Dessine les éléments ornés du thème fantasy"""
    
    @staticmethod
    def draw_ornate_border(surface, rect, color=Colors.BORDER_ORNATE, thickness=3):
        """Dessine une bordure ornée avec coins décorés"""
        # Bordure principale
        pygame.draw.rect(surface, color, rect, thickness)
        
        # Coins ornés (petits losanges)
        corner_size = 12
        corners = [
            (rect.left, rect.top),
            (rect.right - corner_size, rect.top),
            (rect.left, rect.bottom - corner_size),
            (rect.right - corner_size, rect.bottom - corner_size),
        ]
        
        for cx, cy in corners:
            points = [
                (cx + corner_size // 2, cy),
                (cx + corner_size, cy + corner_size // 2),
                (cx + corner_size // 2, cy + corner_size),
                (cx, cy + corner_size // 2),
            ]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, Colors.BG_DEEP, points, 1)
    
    @staticmethod
    def draw_medallion(surface, center, radius, color=Colors.CRYSTAL_BLUE, icon=None):
        """Dessine un médaillon circulaire avec anneau décoratif"""
        x, y = center
        
        # Anneau extérieur
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD, center, radius + 4, 3)
        # Cercle principal
        pygame.draw.circle(surface, color, center, radius)
        # Intérieur plus sombre
        pygame.draw.circle(surface, Colors.BG_DEEP, center, radius - 4)
        # Anneau intérieur décoratif
        pygame.draw.circle(surface, Colors.MYSTIC_GOLD_DARK, center, radius - 8, 2)
        
        # Petits points décoratifs autour
        for i in range(8):
            angle = i * math.pi / 4
            px = x + (radius + 8) * math.cos(angle)
            py = y + (radius + 8) * math.sin(angle)
            pygame.draw.circle(surface, Colors.MYSTIC_GOLD, (int(px), int(py)), 3)
    
    @staticmethod
    def draw_resource_bar(surface, rect, value, max_value, bar_color, bg_color, label=""):
        """Dessine une barre de ressource (Mana, Énergie, etc.)"""
        # Fond de la barre
        pygame.draw.rect(surface, bg_color, rect, border_radius=4)
        
        # Remplissage
        if max_value > 0:
            fill_width = int((rect.width - 4) * (value / max_value))
            if fill_width > 0:
                fill_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, rect.height - 4)
                pygame.draw.rect(surface, bar_color, fill_rect, border_radius=2)
                
                # Effet de brillance
                highlight_rect = pygame.Rect(rect.x + 2, rect.y + 2, fill_width, 4)
                highlight_color = tuple(min(c + 50, 255) for c in bar_color)
                pygame.draw.rect(surface, highlight_color, highlight_rect, border_radius=2)
        
        # Bordure
        pygame.draw.rect(surface, Colors.MYSTIC_GOLD_DARK, rect, 2, border_radius=4)
        
        # Label
        if label:
            font = Fonts.get_font(16, bold=True)
            text = font.render(label, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=(rect.centerx, rect.centery))
            surface.blit(text, text_rect)
    
    @staticmethod
    def draw_fantasy_button(surface, rect, text, font, hovered=False, active=False):
        """Dessine un bouton thématisé fantasy"""
        if active:
            bg_color = Colors.BUTTON_ACTIVE
        elif hovered:
            bg_color = Colors.BUTTON_HOVER
        else:
            bg_color = Colors.BUTTON_BG
        
        # Fond du bouton
        pygame.draw.rect(surface, bg_color, rect, border_radius=8)
        
        # Bordure ornée
        OrnateDrawer.draw_ornate_border(surface, rect, Colors.MYSTIC_GOLD, 2)
        
        # Texte
        text_surface = font.render(text, True, Colors.TEXT_GOLD)
        text_rect = text_surface.get_rect(center=rect.center)
        surface.blit(text_surface, text_rect)
    
    @staticmethod
    def draw_starry_background(surface, width, height, time_offset=0):
        """Dessine un fond étoilé animé"""
        # Dégradé de fond
        for y in range(height):
            ratio = y / height
            r = int(Colors.BG_DEEP[0] + ratio * 15)
            g = int(Colors.BG_DEEP[1] + ratio * 10)
            b = int(Colors.BG_DEEP[2] + ratio * 25)
            pygame.draw.line(surface, (r, g, b), (0, y), (width, y))
        
        # Étoiles (positions fixes avec scintillement)
        import random
        random.seed(42)  # Positions fixes
        for _ in range(100):
            x = random.randint(0, width)
            y = random.randint(0, height)
            base_brightness = random.randint(100, 255)
            # Scintillement
            twinkle = int(50 * math.sin(time_offset + x * 0.01 + y * 0.01))
            brightness = max(50, min(255, base_brightness + twinkle))
            star_color = (brightness, brightness, min(255, brightness + 30))
            size = random.choice([1, 1, 1, 2])
            pygame.draw.circle(surface, star_color, (x, y), size)
        
        # Quelques étoiles brillantes avec croix
        for _ in range(10):
            x = random.randint(50, width - 50)
            y = random.randint(50, height - 50)
            brightness = 200 + int(55 * math.sin(time_offset * 2 + x))
            star_color = (brightness, brightness, 255)
            # Croix
            pygame.draw.line(surface, star_color, (x - 4, y), (x + 4, y), 1)
            pygame.draw.line(surface, star_color, (x, y - 4), (x, y + 4), 1)
            pygame.draw.circle(surface, star_color, (x, y), 2)
