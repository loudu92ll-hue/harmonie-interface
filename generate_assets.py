"""
Génération des assets visuels pour Harmonie
Gemmes, nébuleuses, plume, motifs ornés
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

# === GÉMMES ===

def create_gem(color_name, size=64):
    """Crée une gemme avec facets et brillance"""
    colors = {
        "amethyst": ((150, 50, 200), (100, 20, 150), (200, 100, 255)),
        "sapphire": ((50, 100, 200), (20, 50, 150), (100, 150, 255)),
        "emerald": ((50, 200, 100), (20, 150, 50), (100, 255, 150)),
        "ruby": ((200, 50, 50), (150, 20, 20), (255, 100, 100)),
    }
    c_main, c_dark, c_light = colors.get(color_name, colors["amethyst"])
    
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Forme de gemme (diamant)
    cx, cy = size // 2, size // 2
    w, h = size // 2 - 4, size // 2 - 4
    
    # Facettes
    points = [
        (cx, cy - h),  # haut
        (cx + w, cy),  # droite
        (cx, cy + h),  # bas
        (cx - w, cy),  # gauche
    ]
    
    # Corps principal
    draw.polygon(points, fill=c_main)
    
    # Facettes lumineuses
    draw.polygon([(cx, cy - h), (cx + w//2, cy - h//2), (cx, cy)], fill=c_light)
    draw.polygon([(cx, cy - h), (cx - w//2, cy - h//2), (cx, cy)], fill=c_main)
    draw.polygon([(cx + w, cy), (cx + w//2, cy + h//2), (cx, cy)], fill=c_dark)
    draw.polygon([(cx - w, cy), (cx - w//2, cy + h//2), (cx, cy)], fill=c_dark)
    
    # Reflet
    draw.ellipse([cx - 8, cy - h + 8, cx + 4, cy - h + 20], fill=(255, 255, 255, 150))
    
    # Contour
    draw.polygon(points, outline=(255, 255, 255, 100))
    
    return img

# === NÉBULEUSE ===

def create_nebula(width, height, color1, color2, seed=42):
    """Crée une nébuleuse avec nuages flous"""
    random.seed(seed)
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Plusieurs nuages overlaps
    for _ in range(30):
        x = random.randint(0, width)
        y = random.randint(0, height)
        r = random.randint(50, 200)
        
        # Couleur interpolée
        t = random.random()
        r_col = int(color1[0] * (1-t) + color2[0] * t)
        g_col = int(color1[1] * (1-t) + color2[1] * t)
        b_col = int(color1[2] * (1-t) + color2[2] * t)
        alpha = random.randint(20, 60)
        
        draw.ellipse([x-r, y-r, x+r, y+r], fill=(r_col, g_col, b_col, alpha))
    
    # Flou
    img = img.filter(ImageFilter.GaussianBlur(radius=30))
    return img

# === CONSTELLATION ===

def create_constellation(width, height, num_stars=8, seed=42):
    """Crée une constellation avec étoiles reliées"""
    random.seed(seed)
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Générer des positions d'étoiles
    stars = []
    for _ in range(num_stars):
        x = random.randint(50, width - 50)
        y = random.randint(50, height - 50)
        stars.append((x, y))
    
    # Relier les étoiles proches
    for i, (x1, y1) in enumerate(stars):
        for j, (x2, y2) in enumerate(stars):
            if i >= j:
                continue
            dist = math.sqrt((x2-x1)**2 + (y2-y1)**2)
            if dist < 200:  # Seuil de connexion
                # Ligne fine
                draw.line([x1, y1, x2, y2], fill=(200, 200, 255, 80), width=1)
    
    # Dessiner les étoiles
    for x, y in stars:
        # Glow
        for r in range(8, 0, -2):
            alpha = int(100 * (1 - r/8))
            draw.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, alpha))
        # Étoile centrale
        draw.ellipse([x-3, y-3, x+3, y+3], fill=(255, 255, 255, 255))
        # Croix
        draw.line([x-6, y, x+6, y], fill=(255, 255, 255, 200), width=1)
        draw.line([x, y-6, x, y+6], fill=(255, 255, 255, 200), width=1)
    
    return img

# === PLUME ===

def create_feather(size=80):
    """Crée une plume d'oie décorative"""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Couleur or
    gold = (255, 215, 100, 255)
    gold_dark = (200, 160, 50, 255)
    
    # Forme de plume (courbe)
    points = []
    for i in range(20):
        t = i / 19
        x = size//2 + int(20 * math.sin(t * math.pi * 2))
        y = int(t * size)
        points.append((x, y))
    
    # Corps de la plume
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i+1]
        width = int(8 * (1 - i/len(points)))
        draw.line([x1, y1, x2, y2], fill=gold, width=max(1, width))
    
    # Barbes
    for i in range(2, len(points) - 2, 2):
        x, y = points[i]
        for side in [-1, 1]:
            barbs_length = int(15 * (1 - i/len(points)))
            draw.line([x, y, x + side*barbs_length, y + 5], fill=gold_dark, width=1)
    
    # Pointe
    tip_x, tip_y = points[-1]
    draw.ellipse([tip_x-3, tip_y-3, tip_x+3, tip_y+3], fill=gold)
    
    return img

# === MOTIF DE COIN ORNÉ ===

def create_corner_ornament(size=80, gem_color="amethyst"):
    """Crée un motif de coin orné avec gemme"""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    gold = (255, 215, 100, 255)
    gold_dark = (200, 160, 50, 255)
    
    # Courbes décoratives
    for offset in [0, 8, 16]:
        # Arc de cercle
        draw.arc([offset, offset, size-offset, size-offset], 
                start=180, end=270, fill=gold, width=2)
    
    # Points décoratifs le long de l'arc
    for angle in range(180, 271, 15):
        rad = math.radians(angle)
        r = size//2 - 8
        x = size//2 + int(r * math.cos(rad))
        y = size//2 + int(r * math.sin(rad))
        draw.ellipse([x-2, y-2, x+2, y+2], fill=gold)
    
    # Gemme au centre du coin
    gem = create_gem(gem_color, size=24)
    img.paste(gem, (size//2 - 12, size//2 - 12), gem)
    
    return img

# === BORDER LATÉRALE ===

def create_side_border(width, height, gem_color="amethyst"):
    """Crée une bordure latérale ornée"""
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    gold = (255, 215, 100, 255)
    gold_dark = (200, 160, 50, 255)
    
    # Ligne verticale centrale
    draw.line([width//2, 0, width//2, height], fill=gold, width=2)
    
    # Losanges le long de la ligne
    spacing = 60
    for y in range(30, height - 30, spacing):
        points = [
            (width//2, y - 10),
            (width//2 + 10, y),
            (width//2, y + 10),
            (width//2 - 10, y),
        ]
        draw.polygon(points, fill=gold_dark)
        # Gemme au centre
        gem = create_gem(gem_color, size=12)
        img.paste(gem, (width//2 - 6, y - 6), gem)
    
    return img

# === GÉNÉRATION DE TOUS LES ASSETS ===

def generate_all_assets(output_dir="assets"):
    """Génère tous les assets et les sauvegarde"""
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    print("Génération des assets...")
    
    # Gemmes
    print("  ✓ Gemmes...")
    for color in ["amethyst", "sapphire", "emerald", "ruby"]:
        gem = create_gem(color, size=64)
        gem.save(f"{output_dir}/gem_{color}.png")
    
    # Nébuleuses
    print("  ✓ Nébuleuses...")
    nebula_violet = create_nebula(800, 600, (100, 50, 150), (50, 20, 100), seed=42)
    nebula_violet.save(f"{output_dir}/nebula_violet.png")
    
    nebula_blue = create_nebula(800, 600, (50, 100, 200), (20, 50, 120), seed=123)
    nebula_blue.save(f"{output_dir}/nebula_blue.png")
    
    # Constellations
    print("  ✓ Constellations...")
    constellation1 = create_constellation(400, 300, num_stars=8, seed=42)
    constellation1.save(f"{output_dir}/constellation_1.png")
    
    constellation2 = create_constellation(400, 300, num_stars=6, seed=123)
    constellation2.save(f"{output_dir}/constellation_2.png")
    
    # Plume
    print("  ✓ Plume...")
    feather = create_feather(size=80)
    feather.save(f"{output_dir}/feather.png")
    
    # Motifs de coins
    print("  ✓ Motifs de coins...")
    for gem_color in ["amethyst", "sapphire"]:
        corner = create_corner_ornament(size=80, gem_color=gem_color)
        corner.save(f"{output_dir}/corner_{gem_color}.png")
    
    # Bordures latérales
    print("  ✓ Bordures latérales...")
    side_violet = create_side_border(width=40, height=600, gem_color="amethyst")
    side_violet.save(f"{output_dir}/side_border_violet.png")
    
    side_blue = create_side_border(width=40, height=600, gem_color="sapphire")
    side_blue.save(f"{output_dir}/side_border_blue.png")
    
    print(f"\n✅ Tous les assets générés dans {output_dir}/")
    print("Assets créés:")
    print("  - gem_amethyst.png, gem_sapphire.png, gem_emerald.png, gem_ruby.png")
    print("  - nebula_violet.png, nebula_blue.png")
    print("  - constellation_1.png, constellation_2.png")
    print("  - feather.png")
    print("  - corner_amethyst.png, corner_sapphire.png")
    print("  - side_border_violet.png, side_border_blue.png")

if __name__ == "__main__":
    generate_all_assets()
