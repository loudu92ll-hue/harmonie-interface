"""
Test de l'interface Harmonie Pygame
Vérifie que tous les composants sont fonctionnels
"""
import pygame
import sys
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.mystical_theme import Colors, Fonts, OrnateDrawer

def test_imports():
    """Test que tous les imports fonctionnent"""
    print("✓ Imports du thème mystique...")
    print(f"  ✓ Couleurs: {len(dir(Colors))} attributs")
    print(f"  ✓ Fonts disponibles")
    print(f"  ✓ OrnateDrawer: {len([m for m in dir(OrnateDrawer) if not m.startswith('_')])} méthodes")
    return True

def test_pygame_init():
    """Test l'initialisation de Pygame"""
    print("\n✓ Initialisation Pygame...")
    pygame.init()
    print(f"  ✓ Pygame {pygame.version.ver} initialisé")
    print(f"  ✓ Font module: {pygame.font.get_init()}")
    return True

def test_fonts():
    """Test du chargement des polices"""
    print("\n✓ Test des polices...")
    fonts_to_test = [16, 20, 24, 36]
    for size in fonts_to_test:
        font = Fonts.get_font(size, bold=True)
        text = font.render("Test Harmonie", True, Colors.TEXT_GOLD)
        print(f"  ✓ Police taille {size}: {text.get_width()}x{text.get_height()}px")
    return True

def test_drawing_primitives():
    """Test des primitives de dessin"""
    print("\n✓ Test des primitives de dessin...")
    
    # Créer une surface de test
    test_surface = pygame.Surface((400, 300))
    test_surface.fill(Colors.BG_DEEP)
    
    # Test bordure ornée
    rect = pygame.Rect(50, 50, 300, 200)
    OrnateDrawer.draw_ornate_border(test_surface, rect)
    print("  ✓ Bordure ornée dessinée")
    
    # Test médaillon
    OrnateDrawer.draw_medallion(test_surface, (200, 150), 40, Colors.CRYSTAL_BLUE)
    print("  ✓ Médaillon dessiné")
    
    # Test barre de ressource
    bar_rect = pygame.Rect(50, 250, 300, 30)
    OrnateDrawer.draw_resource_bar(test_surface, bar_rect, 75, 100, Colors.MANA_BAR, Colors.MANA_BAR_BG, "Mana: 75/100")
    print("  ✓ Barre de ressource dessinée")
    
    # Test bouton
    btn_rect = pygame.Rect(50, 100, 150, 40)
    font = Fonts.get_font(18, bold=True)
    OrnateDrawer.draw_fantasy_button(test_surface, btn_rect, "Test Button", font)
    print("  ✓ Bouton fantasy dessiné")
    
    return True

def test_background():
    """Test du fond étoilé"""
    print("\n✓ Test du fond étoilé...")
    test_surface = pygame.Surface((800, 600))
    OrnateDrawer.draw_starry_background(test_surface, 800, 600, time_offset=0)
    print("  ✓ Fond étoilé dessiné (100 étoiles + 10 étoiles brillantes)")
    return True

def main():
    print("=" * 60)
    print("  TEST INTERFACE HARMONIE - MYSTICAL FANTASY")
    print("=" * 60)
    
    try:
        test_imports()
        test_pygame_init()
        test_fonts()
        test_drawing_primitives()
        test_background()
        
        print("\n" + "=" * 60)
        print("  ✓ TOUS LES TESTS SONT PASSÉS !")
        print("=" * 60)
        print("\nPour lancer l'interface complète :")
        print("  python harmonie_app.py")
        print()
        
        pygame.quit()
        return 0
        
    except Exception as e:
        print(f"\n✗ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        pygame.quit()
        return 1

if __name__ == "__main__":
    sys.exit(main())
