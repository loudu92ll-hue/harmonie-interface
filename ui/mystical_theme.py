"""
Harmonie - Thèmes
Thème A : Verre Dépoli & Métal Brossé (Glassmorphism sombre)
Thème B : Carbone Mat & Néon Subtil (Obsidienne)
Dégradé radial optimisé | Icônes PNG
"""
import pygame
import math

# === THÈME A : VERRE DÉPOLI & MÉTAL BROSSÉ ===

class ThemeA:
    name = "A"
    
    # Fonds : bleu nuit avec halo radial bleu indigo
    BG_CENTER = (26, 29, 41)      # #1A1D29 centre plus clair
    BG_EDGE = (13, 15, 22)        # #0D0F16 bords plus sombres
    
    # Panneaux : verre dépoli translucide
    PANEL = (255, 255, 255, 8)    # rgba(255,255,255,0.03)
    PANEL_SOLID = (30, 33, 45)    # Fallback si alpha ne marche pas
    
    # Micro-bordures : gris métallique semi-transparentes
    BORDER = (255, 255, 255, 15)  # rgba(255,255,255,0.06)
    BORDER_SOLID = (60, 65, 80)   # Fallback
    
    # Accents
    ACCENT = (74, 124, 255)       # #4A7CFF bleu cobalt satiné
    ACCENT_GLOW = (100, 150, 255)
    
    # Texte
    TEXT = (240, 242, 248)
    TEXT_DIM = (140, 150, 170)
    
    # Avatars
    AVATAR_H = (74, 124, 255)
    AVATAR_U = (255, 215, 100)    # Or pour l'utilisateur
    ONLINE = (34, 197, 94)
    
    # Barres
    MANA = (74, 124, 255)
    MANA_BG = (30, 35, 50)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (60, 30, 30)
    
    # Coins arrondis
    RADIUS = 10
    RADIUS_BUBBLE = 14
    RADIUS_WINDOW = 14

# === THÈME B : CARBONE MAT & NÉON SUBTIL ===

class ThemeB:
    name = "B"
    
    # Fonds : obsidienne mate
    BG = (13, 13, 15)             # #0D0D0F obsidienne
    PANEL = (22, 22, 26)          # Panneaux légèrement plus clairs
    PANEL_RAISED = (28, 28, 33)   # Boutons en relief
    
    # Micro-grille de points
    GRID_DOT = (30, 30, 35)
    
    # Micro-bordures
    BORDER = (40, 40, 48)
    BORDER_ACTIVE = (0, 212, 255, 100)  # Lueur cyan subtile
    
    # Accents
    ACCENT = (0, 212, 255)        # #00D4FF cyan néon
    ACCENT_DIM = (0, 150, 180)
    
    # Texte
    TEXT = (220, 225, 235)
    TEXT_DIM = (120, 130, 145)
    
    # Avatars
    AVATAR_H = (0, 212, 255)
    AVATAR_U = (255, 215, 100)    # Or pour l'utilisateur
    ONLINE = (34, 197, 94)
    
    # Barres
    MANA = (0, 212, 255)
    MANA_BG = (20, 30, 35)
    ENERGY = (239, 68, 68)
    ENERGY_BG = (50, 25, 25)
    
    # Coins arrondis
    RADIUS = 10
    RADIUS_BUBBLE = 14
    RADIUS_WINDOW = 14

# === POLICES ===

class Fonts:
    _cache = {}
    _font_path = None
    
    @staticmethod
    def _get_font_path():
        if Fonts._font_path is not None:
            return Fonts._font_path
        import os
        import platform
        if platform.system() == "Windows":
            candidates = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"]
        else:
            candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        for path in candidates:
            if os.path.exists(path):
                Fonts._font_path = path
                return path
        return None
    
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
            f = pygame.font.Font(None, size)
            if bold:
                f.set_bold(True)
            Fonts._cache[key] = f
        return Fonts._cache[key]

# === DESSIN ===

class Draw:
    """Fonctions de dessin pour les deux themes"""
    
    # Cache du fond pour éviter de le redessiner à chaque frame
    _bg_cache = {}
    
    @staticmethod
    def get_theme(name):
        return ThemeA if name == "A" else ThemeB
    
    @staticmethod
    def bg(surface, w, h, theme, t=0):
        """Fond selon le theme — avec cache pour performance"""
        cache_key = (theme.name, w, h)
        
        if cache_key not in Draw._bg_cache:
            bg_surf = pygame.Surface((w, h))
            
            if theme.name == "A":
                # Dégradé radial FLUIDE : interpolation ligne par ligne
                cx, cy = w // 2, h // 2
                max_d = math.sqrt(cx**2 + cy**2)
                
                # Créer un petit dégradé puis le scaler pour fluidité
                small_w, small_h = w // 8, h // 8
                small = pygame.Surface((small_w, small_h))
                scx, scy = small_w // 2, small_h // 2
                smax_d = math.sqrt(scx**2 + scy**2)
                
                for y in range(small_h):
                    for x in range(small_w):
                        d = math.sqrt((x-scx)**2 + (y-scy)**2)
                        r = min(1.0, d / smax_d)
                        col = tuple(int(theme.BG_CENTER[i]*(1-r) + theme.BG_EDGE[i]*r) for i in range(3))
                        small.set_at((x, y), col)
                
                # Scaler en plein format avec interpolation fluide
                bg_surf = pygame.transform.smoothscale(small, (w, h))
            else:
                # Obsidienne mat + micro-grille de points
                pygame.draw.rect(bg_surf, theme.BG, (0, 0, w, h))
                for x in range(12, w, 24):
                    for y in range(12, h, 24):
                        pygame.draw.circle(bg_surf, theme.GRID_DOT, (x, y), 1)
            
            Draw._bg_cache[cache_key] = bg_surf
        
        surface.blit(Draw._bg_cache[cache_key], (0, 0))
    
    @staticmethod
    def panel(surface, rect, theme):
        """Panneau avec micro-bordure"""
        if theme.name == "A":
            s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, theme.PANEL, s.get_rect(), border_radius=theme.RADIUS)
            surface.blit(s, (rect.x, rect.y))
            pygame.draw.rect(surface, theme.BORDER_SOLID, rect, 1, border_radius=theme.RADIUS)
        else:
            pygame.draw.rect(surface, theme.PANEL, rect, border_radius=theme.RADIUS)
            pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
    
    @staticmethod
    def message(surface, x, y, text, is_user, theme, font, max_w=500, icon_surfaces=None, attachment=None, media_rects=None):
        """Message avec bulle — Harmonie a DROITE, utilisateur a GAUCHE
        Utilise les icônes PNG pour les avatars"""
        from ui.media import draw_media, media_dimensions, media_height
        from ui.text_layout import wrap_text

        lines = wrap_text(text, font, max_w - 60)
        
        lh = font.get_height() + 2
        pad = 12
        media_width = 0
        if attachment:
            media_width, _ = media_dimensions(attachment, max_w - 2 * pad)
        text_width = max(font.size(line)[0] for line in lines) + 2 * pad + 40
        bw = min(max_w, max(text_width, media_width + 2 * pad if attachment else 0))
        bh = len(lines) * lh + 2 * pad
        if attachment:
            bh += media_height(attachment, bw - 2 * pad)
        
        av_size = 36
        if is_user:
            bx = x
            ax = x - av_size - 10
        else:
            bx = x - bw
            ax = x - av_size - 10
        
        # Avatar avec icône PNG
        ac = (ax + av_size//2, y + av_size//2)
        avatar_icon = "crown" if is_user else "harmonie"
        
        if icon_surfaces and avatar_icon in icon_surfaces:
            avatar_surf = icon_surfaces[avatar_icon]
            if avatar_surf.get_width() != av_size:
                avatar_surf = pygame.transform.smoothscale(avatar_surf, (av_size, av_size))
            
            # Fond circulaire coloré
            ac_color = theme.AVATAR_U if is_user else theme.AVATAR_H
            pygame.draw.circle(surface, ac_color, ac, av_size//2)
            pygame.draw.circle(surface, theme.BORDER_SOLID if theme.name == "A" else theme.BORDER, ac, av_size//2, 1)
            
            # Icône par-dessus
            icon_surf = avatar_surf.copy()
            icon_surf = Draw._recolor_surface(icon_surf, (255, 255, 255))
            surface.blit(icon_surf, icon_surf.get_rect(center=ac))
        else:
            # Fallback : cercle avec lettre
            ac_color = theme.AVATAR_U if is_user else theme.AVATAR_H
            pygame.draw.circle(surface, ac_color, ac, av_size//2)
            id_font = Fonts.get(16, bold=True)
            id_char = "U" if is_user else "H"
            id_surf = id_font.render(id_char, True, (255, 255, 255))
            surface.blit(id_surf, id_surf.get_rect(center=ac))
        
        # Point online pour Harmonie
        if not is_user and theme.name == "A":
            pygame.draw.circle(surface, theme.ONLINE, (ac[0]+12, ac[1]+12), 4)
            pygame.draw.circle(surface, (20, 20, 25), (ac[0]+12, ac[1]+12), 4, 1)
        
        # Bulle
        bubble_rect = pygame.Rect(bx, y, bw, bh)
        if theme.name == "A":
            bs = pygame.Surface((bw, bh), pygame.SRCALPHA)
            if is_user:
                pygame.draw.rect(bs, (70, 65, 45, 200), bs.get_rect(), border_radius=theme.RADIUS_BUBBLE)
                tc = (255, 215, 100)  # Or pour l'utilisateur
            else:
                pygame.draw.rect(bs, (45, 48, 60, 200), bs.get_rect(), border_radius=theme.RADIUS_BUBBLE)
                tc = theme.TEXT
            surface.blit(bs, (bx, y))
        else:
            # Ombre douce
            sh = pygame.Surface((bw, bh), pygame.SRCALPHA)
            pygame.draw.rect(sh, (0, 0, 0, 40), sh.get_rect(), border_radius=theme.RADIUS_BUBBLE)
            surface.blit(sh, (bx+2, y+2))
            if is_user:
                pygame.draw.rect(surface, (35, 32, 25), bubble_rect, border_radius=theme.RADIUS_BUBBLE)
                tc = (255, 215, 100)
            else:
                pygame.draw.rect(surface, theme.PANEL_RAISED, bubble_rect, border_radius=theme.RADIUS_BUBBLE)
                tc = theme.TEXT
            pygame.draw.rect(surface, theme.BORDER, bubble_rect, 1, border_radius=theme.RADIUS_BUBBLE)
        
        ty = y + pad
        for line in lines:
            ls = font.render(line, True, tc)
            surface.blit(ls, (bx + pad, ty))
            ty += lh
        if attachment:
            media_rect = draw_media(surface, attachment, bx + pad, ty, theme, bw - 2 * pad)
            if media_rects is not None:
                media_rects.append((media_rect, attachment))
        
        return bh + 15
    
    @staticmethod
    def _recolor_surface(surf, color):
        """Recolorie une surface en gardant la transparence"""
        recolored = surf.copy()
        recolored.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
        return recolored
    
    @staticmethod
    def _crop_text(surface, max_width):
        if max_width <= 0 or surface.get_width() <= max_width:
            return surface
        return surface.subsurface((surface.get_width() - max_width, 0, max_width, surface.get_height()))

    @staticmethod
    def input_box(surface, rect, theme, text="", placeholder="Écrivez votre message...", active=False):
        """Zone de saisie avec texte centré et clipping horizontal."""
        if theme.name == "A":
            s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(s, (40, 44, 58, 200), s.get_rect(), border_radius=theme.RADIUS)
            surface.blit(s, (rect.x, rect.y))
            pygame.draw.rect(surface, theme.BORDER_SOLID, rect, 1, border_radius=theme.RADIUS)
            if active:
                pygame.draw.rect(surface, theme.ACCENT, rect, 1, border_radius=theme.RADIUS)
        else:
            pygame.draw.rect(surface, (18, 18, 22), rect, border_radius=theme.RADIUS)
            pygame.draw.line(surface, (10, 10, 12), (rect.x+4, rect.y+2), (rect.right-4, rect.y+2), 2)
            pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
            if active:
                pygame.draw.rect(surface, theme.ACCENT, rect, 1, border_radius=theme.RADIUS)
        
        font = Fonts.get(14)
        value = text if text else placeholder
        color = theme.TEXT if text else theme.TEXT_DIM
        ts = font.render(value, True, color)
        ts = Draw._crop_text(ts, rect.width - 24)
        surface.blit(ts, (rect.x + 12, rect.centery - ts.get_height() // 2))

    @staticmethod
    def mic_button(surface, rect, theme, active=False, icon_surfaces=None):
        """Bouton micro circulaire harmonisé avec les autres contrôles."""
        center = rect.center
        radius = rect.width // 2
        if active:
            pygame.draw.circle(surface, theme.ENERGY, center, radius)
            pygame.draw.circle(surface, theme.TEXT, center, radius, 2)
        else:
            fill = (40, 44, 58) if theme.name == "A" else theme.PANEL_RAISED
            border = theme.BORDER_SOLID if theme.name == "A" else theme.BORDER
            pygame.draw.circle(surface, fill, center, radius)
            pygame.draw.circle(surface, border, center, radius, 1)

        if icon_surfaces and "mic" in icon_surfaces:
            icon = icon_surfaces["mic"]
            target_size = max(16, rect.width - 14)
            if icon.get_width() != target_size:
                icon = pygame.transform.smoothscale(icon, (target_size, target_size))
            color = (255, 255, 255) if active else theme.TEXT_DIM
            icon = Draw._recolor_surface(icon, color)
            surface.blit(icon, icon.get_rect(center=center))
    
    @staticmethod
    def button(surface, rect, text, theme, primary=False, icon_name=None, icon_surfaces=None):
        """Bouton — style reference, supporte les icônes PNG"""
        font = Fonts.get(14, bold=primary)
        
        if primary:
            # Bouton principal : fond accent satiné
            pygame.draw.rect(surface, theme.ACCENT, rect, border_radius=theme.RADIUS)
            # Légère ombre en bas pour relief
            pygame.draw.line(surface, tuple(c//2 for c in theme.ACCENT),
                           (rect.x+4, rect.bottom-2), (rect.right-4, rect.bottom-2), 2)
            ts = font.render(text, True, (255, 255, 255))
        else:
            # Bouton secondaire : relief doux
            if theme.name == "A":
                s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                pygame.draw.rect(s, (255, 255, 255, 12), s.get_rect(), border_radius=theme.RADIUS)
                surface.blit(s, (rect.x, rect.y))
            else:
                pygame.draw.rect(surface, theme.PANEL_RAISED, rect, border_radius=theme.RADIUS)
            pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=theme.RADIUS)
            ts = font.render(text, True, theme.TEXT)
        
        # Icône optionnelle
        if icon_name and icon_surfaces and icon_name in icon_surfaces:
            icon_surf = icon_surfaces[icon_name]
            icon_size = rect.height - 8
            if icon_surf.get_width() != icon_size:
                icon_surf = pygame.transform.smoothscale(icon_surf, (icon_size, icon_size))
            icon_surf = Draw._recolor_surface(icon_surf, (255, 255, 255) if primary else theme.TEXT)
            icon_x = rect.x + 8
            surface.blit(icon_surf, icon_surf.get_rect(midleft=(icon_x, rect.centery)))
            # Décaler le texte
            text_x = icon_x + icon_size + 5
            surface.blit(ts, ts.get_rect(midleft=(text_x, rect.centery)))
        else:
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
    
    @staticmethod
    def scrollbar(surface, rect, theme, scroll_pos, total_height, visible_height):
        """Scrollbar verticale"""
        pygame.draw.rect(surface, theme.BORDER, rect, border_radius=3)
        if total_height > visible_height:
            thumb_height = max(20, int(rect.height * visible_height / total_height))
            max_scroll = total_height - visible_height
            if max_scroll > 0:
                thumb_y = rect.y + int((rect.height - thumb_height) * scroll_pos / max_scroll)
            else:
                thumb_y = rect.y
            thumb_rect = pygame.Rect(rect.x, thumb_y, rect.width, thumb_height)
            pygame.draw.rect(surface, theme.ACCENT, thumb_rect, border_radius=3)
