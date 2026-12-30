"""
Harmonie - Conversion Emoji en Image
Convertit les emojis en PNG pour les afficher dans pygame
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Dossier pour les emojis convertis
EMOJI_DIR = Path(__file__).parent.parent / "data" / "emojis"
EMOJI_DIR.mkdir(parents=True, exist_ok=True)

# Mapping des emojis vers leurs noms de fichiers
EMOJI_MAP = {
    "👤": "user",
    "🕐": "history",
    "⚙️": "settings",
    "⏻": "power",
    "🎤": "mic",
    "🔗": "link",
    "✨": "sparkles",
    "👑": "crown",
    "💬": "chat",
    "📚": "books",
    "🔧": "wrench",
    "📊": "chart",
}

# Polices emoji disponibles sur Windows
EMOJI_FONTS_WINDOWS = [
    "C:/Windows/Fonts/segoeuiemoji.ttf",
    "C:/Windows/Fonts/seguiemj.ttf",
]

# Polices emoji disponibles sur Linux/Mac
EMOJI_FONTS_LINUX = [
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    "/System/Library/Fonts/Apple Color Emoji.ttc",
]


def find_emoji_font():
    """Trouve une police qui supporte les emojis"""
    import platform
    
    if platform.system() == "Windows":
        fonts = EMOJI_FONTS_WINDOWS
    else:
        fonts = EMOJI_FONTS_LINUX
    
    for font_path in fonts:
        if os.path.exists(font_path):
            return font_path
    
    return None


def emoji_to_image(emoji: str, size: int = 64) -> Image.Image:
    """Convertit un emoji en image PIL — taille par défaut 64px pour netteté"""
    font_path = find_emoji_font()
    
    if font_path is None:
        # Fallback : dessiner un cercle avec une lettre
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([2, 2, size-2, size-2], fill=(100, 150, 255, 255))
        return img
    
    try:
        font = ImageFont.truetype(font_path, size)
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.text((size//2, size//2), emoji, font=font, fill=(255, 255, 255, 255), anchor="mm")
        return img
    except Exception as e:
        print(f"Erreur conversion emoji {emoji}: {e}")
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([2, 2, size-2, size-2], fill=(100, 150, 255, 255))
        return img


def get_emoji_image(emoji: str, size: int = 64) -> Image.Image:
    """Récupère ou génère l'image d'un emoji (avec cache) — 64px par défaut"""
    emoji_name = EMOJI_MAP.get(emoji, "unknown")
    cache_file = EMOJI_DIR / f"{emoji_name}_{size}.png"
    
    if cache_file.exists():
        return Image.open(cache_file)
    
    img = emoji_to_image(emoji, size)
    img.save(cache_file)
    return img


def load_all_emojis(size: int = 64) -> dict:
    """Charge tous les emojis convertis — 64px par défaut"""
    result = {}
    for emoji, name in EMOJI_MAP.items():
        img = get_emoji_image(emoji, size)
        result[name] = img
    return result


# === TEST ===

if __name__ == "__main__":
    print("Test conversion emojis...")
    font = find_emoji_font()
    print(f"Police emoji trouvée: {font}")
    
    emojis = load_all_emojis(size=32)
    print(f"Emojis convertis: {list(emojis.keys())}")
    
    # Sauvegarder un aperçu
    preview = Image.new('RGBA', (300, 100), (30, 30, 40, 255))
    x = 10
    for name, img in emojis.items():
        preview.paste(img, (x, 30), img)
        x += 40
    preview.save(EMOJI_DIR / "preview.png")
    print(f"Aperçu sauvegardé: {EMOJI_DIR / 'preview.png'}")
