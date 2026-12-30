"""
Harmonie - Thèmes (version zéro)
Thème A : Dark Glassmorphism | Thème B : Light Editorial
Basé sur la maquette de référence utilisateur
"""
import pygame
import math

# === THÈME A : DARK GLASSMORPHISM ===

class ThemeA:
    name = "A"
    
    # Couleurs exactes de la maquette
    BG_CENTER = (15, 19, 26)      # #0F131A
    BG_EDGE = (22, 27, 38)        # #161B26
    PANEL = (255, 255, 255, 10)   # rgba(255,255,255,0.04)
    BORDER = (255, 255, 255, 20)  # rgba(255,255,255,0.08)
    
    ACCENT = (59, 130, 246)       # #3B82F6
    TEXT = (255, 255, 255)
    TEXT_DIM = (148, 163, 184)
    
    AVATAR_H = (59, 130, 246)
    AVATAR_U = (148, 163, 184)
    ONLINE = (34, 197, 94)
    
    MANA = (59, 130, 246)
    MANA_BG = (30, 41, 59)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (69, 26, 26)
    
    RADIUS = 8
    RADIUS_BUBBLE = 12

# === THÈME B : LIGHT EDITORIAL ===

class ThemeB:
    name = "B"
    
    # Couleurs exactes de la maquette
    BG = (248, 250, 252)          # #F8FAFC
    PANEL = (255, 255, 255)
    BORDER = (226, 232, 240)      # #E2E8F0
    GRID = (241, 245, 249)        # Micro-grille
    
    ACCENT = (59, 130, 246)       # #3B82F6
    TEXT = (15, 23, 42)           # slate-900
    TEXT_DIM = (100, 116, 139)    # slate-500
    
    AVATAR_H = (59, 130, 246)
    AVATAR_U = (100, 116, 139)
    ONLINE = (34, 197, 94)
    
    MANA = (59, 130, 246)
    MANA_BG = (219, 234, 254)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (254, 226, 226)
    
    RADIUS = 8
    RADIUS_BUBBLE = 12

# === POLICES ===

class Fonts:
    _cache = {}
    _font_path = None
    
    @staticmethod
    def _get_font_path():
        """Trouve une police TTF nette (Segoe UI sur Windows)"""
        if Fonts._font_path is not None:
            return Fonts._font_path
        
        import os
        import platform
        
        if platform.system() == "Windows":
            candidates = [
                "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/segoeuib.ttf",  # Bold
            ]
        else:
            candidates = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ]
        
        for path in candidates:
            if os.path.exists(path):
                Fonts._font_path = path
                return path
        
        return None  # Fallback sur police pygame par défaut
    
    @staticmethod
    def get(size, bold=False):
        key = (size, bold)
        if key not in Fonts._cache:
            font_path = Fonts._get_font_path()
            if font_path:
                try:
                    f = pygame.font.Font(font_path, size)
                    if bold:
                        f.set_bold(True)
                    Fonts._cache[key] = f
                    return f
                except:
                    pass
            # Fallback sur police pygame par défaut
            f = pygame.font.Font(None, size)
            if bold:
                f.set_bold(True)
            Fonts._cache[key] = f
        return Fonts._cache[key]

# === DESSIN ===

class Draw:
    """Fonctions de dessin simples pour les deux thèmes"""
    
    @staticmethod
    def get_theme(name):
        return ThemeA if name == "A" else ThemeB
    
    @staticmethod
    def bg(surface, w, h, theme, t=0):
        """Fond selon le thème"""
        if theme.name == "A":
            # Dégradé radial simple
            cx, cy = w // 2, h // 2
            max_d = math.sqrt(cx**2 + cy**2)
            for y in range(0, h, 4):
                for x in range(0, w, 4):
                    d = math.sqrt((x-cx)**2 + (y-cy)**2)
                    r = min(1.0, d / max_d)
                    col = tuple(int(theme.BG_CENTER[i]*(1-r) + theme.BG_EDGE[i]*r) for i in range(3))
                    pygame.draw.rect(surface, col, (x, y, 4, 4))
        else:
            # Fond clair + micro-grille
            pygame.draw.rect(surface, theme.BG, (0, 0, w, h))
            for x in range(0, w, 32):
                pygame.draw.line(surface, theme.GRID, (x, 0), (x, h), 1)
            for y in range(0, h, 32):
                pygame.draw.line(surface, theme.GRID, (0, y), (w, y), 1)
    
    @staticmethod
    def panel(surface, rect, theme):
        """Panneau avec micro-bordure"""
        if theme.name == "A":
            s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, theme.PANEL, s.get_rect(), border_radius=theme.RADIUS)
            surface.blit(s, (rect.x, rect.y))
        else:
            pygame.draw.rect(surface, theme.PANEL, rect, border_radius=theme.RADIUS)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
    
    @staticmethod
    def message(surface, x, y, text, is_user, theme, font, max_w=500):
        """Message avec bulle arrondie — Harmonie à DROITE, utilisateur à GAUCHE"""
        # Wrapper
        words = text.split(' ')
        lines, current = [], []
        for word in words:
            test = ' '.join(current + [word])
            if font.size(test)[0] > max_w - 60:
                if current:
                    lines.append(' '.join(current))
                    current = [word]
                else:
                    lines.append(word)
            else:
                current.append(word)
        if current:
            lines.append(' '.join(current))
        
        # Taille bulle
        lh = font.get_height() + 2
        pad = 12
        bw = min(max_w, max(font.size(l)[0] for l in lines) + 2*pad + 40)
        bh = len(lines) * lh + 2 * pad
        
        # Position INVERSÉE : Harmonie à DROITE, utilisateur à GAUCHE
        av_size = 32
        if is_user:
            # Utilisateur : à GAUCHE
            bx = x
            ax = x - av_size - 10
        else:
            # Harmonie : à DROITE
            bx = x - bw
            ax = x - av_size - 10
        
        # Avatar
        ac = (ax + av_size//2, y + av_size//2)
        if is_user:
            # Utilisateur : couronne emoji (sera remplacé par image)
            ac_color = theme.AVATAR_U
        else:
            # Harmonie : lama emoji (sera remplacé par image)
            ac_color = theme.AVATAR_H
        pygame.draw.circle(surface, ac_color, ac, av_size//2)
        
        # Lettre dans l'avatar (fallback)
        id_font = Fonts.get(14, bold=True)
        if is_user:
            id_char = "👑"  # Couronne pour l'utilisateur
        else:
            id_char = "🦙"  # Lama pour Harmonie
        id_surf = id_font.render(id_char, True, (255,255,255))
        surface.blit(id_surf, id_surf.get_rect(center=ac))
        
        # Point en ligne (thème A seulement, pour Harmonie)
        if not is_user and theme.name == "A":
            pygame.draw.circle(surface, theme.ONLINE, (ac[0]+10, ac[1]+10), 4)
        
        # Bulle
        bubble_rect = pygame.Rect(bx, y, bw, bh)
        if theme.name == "A":
            bs = pygame.Surface((bw, bh), pygame.SRCALPHA)
            if is_user:
                # Bulle utilisateur : dorée
                pygame.draw.rect(bs, (80, 70, 40, 200), bs.get_rect(), border_radius=theme.RADIUS_BUBBLE)
                tc = (255, 215, 100)  # Texte doré
            else:
                # Bulle Harmonie : grise
                pygame.draw.rect(bs, (50, 50, 65, 200), bs.get_rect(), border_radius=theme.RADIUS_BUBBLE)
                tc = theme.TEXT
            surface.blit(bs, (bx, y))
        else:
            # Ombre
            sh = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(sh, (0,0,0,30), sh.get_rect(), border_radius=theme.RADIUS_BUBBLE)
            surface.blit(sh, (bx+2, y+2))
            if is_user:
                pygame.draw.rect(surface, (255, 250, 230), bubble_rect, border_radius=theme.RADIUS_BUBBLE)  # Fond doré clair
                tc = (180, 140, 50)  # Texte doré foncé
            else:
                pygame.draw.rect(surface, (255,255,255), bubble_rect, border_radius=theme.RADIUS_BUBBLE)
                tc = theme.TEXT
            pygame.draw.rect(surface, theme.BORDER, bubble_rect, 1, border_radius=theme.RADIUS_BUBBLE)
        
        # Texte
        ty = y + pad
        for line in lines:
            ls = font.render(line, True, tc)
            surface.blit(ls, (bx + pad, ty))
            ty += lh
        
        return bh + 15
    
    @staticmethod
    def input_box(surface, rect, theme, text="", placeholder="Écrivez votre message...", active=False):
        """Zone de saisie"""
        if theme.name == "A":
            s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, (40, 40, 55, 200), s.get_rect(), border_radius=theme.RADIUS)
            surface.blit(s, (rect.x, rect.y))
        else:
            pygame.draw.rect(surface, (255,255,255), rect, border_radius=theme.RADIUS)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
        
        font = Fonts.get(14)
        if text:
            ts = font.render(text, True, theme.TEXT)
            surface.blit(ts, (rect.x + 12, rect.centery - 8))
        else:
            ps = font.render(placeholder, True, theme.TEXT_DIM)
            surface.blit(ps, (rect.x + 12, rect.centery - 8))
    
    @staticmethod
    def button(surface, rect, text, theme, primary=False, font=None):
        """Bouton"""
        if font is None:
            font = Fonts.get(13, bold=primary)
        if primary:
            pygame.draw.rect(surface, theme.ACCENT, rect, border_radius=theme.RADIUS)
            ts = font.render(text, True, (255,255,255))
        else:
            pygame.draw.rect(surface, theme.PANEL if theme.name=="B" else (40,40,55), rect, border_radius=theme.RADIUS)
            pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
            ts = font.render(text, True, theme.TEXT)
        surface.blit(ts, ts.get_rect(center=rect.center))
    
    @staticmethod
    def resource_bar(surface, rect, value, max_v, color, bg_color, label, theme):
        """Barre de ressource"""
        pygame.draw.rect(surface, bg_color, rect, border_radius=3)
        if max_v > 0:
            fw = int((rect.width - 4) * (value / max_v))
            if fw > 0:
                pygame.draw.rect(surface, color, pygame.Rect(rect.x+2, rect.y+2, fw, rect.height-4), border_radius=2)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=3)
        if label:
            f = Fonts.get(11, bold=True)
            ts = f.render(label, True, theme.TEXT)
            surface.blit(ts, ts.get_rect(center=rect.center))
