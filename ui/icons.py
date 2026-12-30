"""
Harmonie - Icônes professionnelles
Génère des icônes PNG nettes avec PIL (style wireframe moderne)
"""
from pathlib import Path
from PIL import Image, ImageDraw

ICON_DIR = Path(__file__).parent.parent / "data" / "icons"
ICON_DIR.mkdir(parents=True, exist_ok=True)

# Couleurs
WHITE = (240, 242, 248, 255)
DIM = (140, 150, 170, 255)
ACCENT = (74, 124, 255, 255)
CYAN = (0, 212, 255, 255)


def _new_icon(size=64):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def icon_user(size=64):
    """Icône personne"""
    img, d = _new_icon(size)
    s = size
    # Tête
    d.ellipse([s*0.35, s*0.15, s*0.65, s*0.45], outline=WHITE, width=3)
    # Corps
    d.arc([s*0.2, s*0.45, s*0.8, s*0.95], 180, 360, fill=WHITE, width=3)
    d.line([s*0.2, s*0.7, s*0.2, s*0.85], fill=WHITE, width=3)
    d.line([s*0.8, s*0.7, s*0.8, s*0.85], fill=WHITE, width=3)
    return img


def icon_history(size=64):
    """Icône horloge"""
    img, d = _new_icon(size)
    s = size
    # Cercle
    d.ellipse([s*0.1, s*0.1, s*0.9, s*0.9], outline=WHITE, width=3)
    # Aiguilles
    d.line([s*0.5, s*0.5, s*0.5, s*0.25], fill=WHITE, width=3)  # Heure
    d.line([s*0.5, s*0.5, s*0.7, s*0.5], fill=WHITE, width=3)   # Minute
    # Centre
    d.ellipse([s*0.45, s*0.45, s*0.55, s*0.55], fill=WHITE)
    return img


def icon_settings(size=64):
    """Icône engrenage"""
    img, d = _new_icon(size)
    s = size
    cx, cy = s*0.5, s*0.5
    # Corps central
    d.ellipse([cx-s*0.15, cy-s*0.15, cx+s*0.15, cy+s*0.15], outline=WHITE, width=3)
    # Dents (8 dents)
    import math
    for i in range(8):
        angle = i * math.pi / 4
        x1 = cx + math.cos(angle) * s*0.15
        y1 = cy + math.sin(angle) * s*0.15
        x2 = cx + math.cos(angle) * s*0.35
        y2 = cy + math.sin(angle) * s*0.35
        d.line([x1, y1, x2, y2], fill=WHITE, width=4)
    return img


def icon_system(size=64):
    """Icône écran/monitor"""
    img, d = _new_icon(size)
    s = size
    # Écran
    d.rounded_rectangle([s*0.15, s*0.2, s*0.85, s*0.7], radius=4, outline=WHITE, width=3)
    # Pied
    d.line([s*0.5, s*0.7, s*0.5, s*0.85], fill=WHITE, width=3)
    d.line([s*0.3, s*0.85, s*0.7, s*0.85], fill=WHITE, width=3)
    return img


def icon_mic(size=64):
    """Icône microphone professionnelle"""
    img, d = _new_icon(size)
    s = size
    cx = s * 0.5
    # Tête du micro (capsule)
    d.rounded_rectangle([cx-s*0.12, s*0.15, cx+s*0.12, s*0.55], radius=8, outline=WHITE, width=3)
    # Grille (lignes horizontales)
    for i in range(3):
        y = s*0.25 + i * s*0.1
        d.line([cx-s*0.08, y, cx+s*0.08, y], fill=WHITE, width=2)
    # Support (arc)
    d.arc([cx-s*0.2, s*0.35, cx+s*0.2, s*0.75], 0, 180, fill=WHITE, width=3)
    # Pied
    d.line([cx, s*0.75, cx, s*0.88], fill=WHITE, width=3)
    d.line([cx-s*0.12, s*0.88, cx+s*0.12, s*0.88], fill=WHITE, width=3)
    return img


def icon_send(size=64):
    """Icône envoi (avion papier)"""
    img, d = _new_icon(size)
    s = size
    # Avion papier stylisé
    d.polygon([
        (s*0.15, s*0.5),
        (s*0.85, s*0.2),
        (s*0.6, s*0.5),
        (s*0.85, s*0.8),
    ], outline=WHITE, width=3)
    d.line([s*0.15, s*0.5, s*0.6, s*0.5], fill=WHITE, width=3)
    return img


def icon_crown(size=64):
    """Icône couronne pour l'utilisateur"""
    img, d = _new_icon(size)
    s = size
    # Base de la couronne
    d.rectangle([s*0.2, s*0.6, s*0.8, s*0.75], outline=WHITE, width=3)
    # Pointes
    d.polygon([
        (s*0.2, s*0.6),
        (s*0.3, s*0.3),
        (s*0.4, s*0.6),
        (s*0.5, s*0.2),
        (s*0.6, s*0.6),
        (s*0.7, s*0.3),
        (s*0.8, s*0.6),
    ], outline=WHITE, width=3)
    return img


def icon_harmonie(size=64):
    """Icône Harmonie (onde/onde sonore stylisée)"""
    img, d = _new_icon(size)
    s = size
    cx, cy = s*0.5, s*0.5
    # Ondes concentriques
    for r in [0.15, 0.25, 0.35]:
        d.arc([cx-s*r, cy-s*r, cx+s*r, cy+s*r], 0, 360, fill=WHITE, width=2)
    # Centre
    d.ellipse([cx-s*0.08, cy-s*0.08, cx+s*0.08, cy+s*0.08], fill=WHITE)
    return img


# Mapping des icônes
ICONS = {
    "user": icon_user,
    "history": icon_history,
    "settings": icon_settings,
    "system": icon_system,
    "mic": icon_mic,
    "send": icon_send,
    "crown": icon_crown,
    "harmonie": icon_harmonie,
}


def get_icon(name: str, size: int = 64, color=None) -> Image.Image:
    """Récupère ou génère une icône (avec cache)"""
    cache_file = ICON_DIR / f"{name}_{size}.png"
    
    if cache_file.exists():
        return Image.open(cache_file)
    
    if name in ICONS:
        img = ICONS[name](size)
    else:
        img, d = _new_icon(size)
        d.ellipse([4, 4, size-4, size-4], outline=WHITE, width=3)
    
    img.save(cache_file)
    return img


def load_all_icons(size: int = 64) -> dict:
    """Charge toutes les icônes"""
    return {name: get_icon(name, size) for name in ICONS.keys()}


if __name__ == "__main__":
    print("Génération des icônes...")
    icons = load_all_icons(64)
    print(f"Icônes générées: {list(icons.keys())}")
    
    # Aperçu
    preview = Image.new('RGBA', (len(icons) * 80, 100), (30, 30, 40, 255))
    x = 10
    for name, img in icons.items():
        preview.paste(img, (x, 18), img)
        x += 80
    preview.save(ICON_DIR / "preview.png")
    print(f"Aperçu: {ICON_DIR / 'preview.png'}")
