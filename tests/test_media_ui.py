"""Tests du rendu des pièces jointes dans les bulles."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame

from ui.media import draw_media, validate_image_preview
from ui.mystical_theme import Draw, Fonts, ThemeA
from ui.text_layout import message_text_height, wrap_text


class MediaUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_shared_text_height_matches_wrapping(self):
        font = Fonts.get(15)
        text = "Un texte suffisamment long pour passer sur plusieurs lignes dans la bulle"
        lines = wrap_text(text, font, 300)
        self.assertEqual(message_text_height(text, font, 300), len(lines) * (font.get_height() + 2) + 39)

    def test_image_is_drawn_with_rounded_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "image.png"
            image = pygame.Surface((32, 32), pygame.SRCALPHA)
            image.fill((255, 0, 0, 255))
            pygame.image.save(image, str(path))
            surface = pygame.Surface((800, 600))
            attachment = {"type": "image", "path": str(path)}
            preview = validate_image_preview(attachment)
            self.assertTrue(preview["valid"])
            self.assertEqual((preview["width"], preview["height"]), (32, 32))
            rect = draw_media(surface, attachment, 10, 10, ThemeA, 320)
            self.assertEqual((rect.width, rect.height), (320, 180))

    def test_message_returns_media_click_rectangle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "image.png"
            pygame.image.save(pygame.Surface((32, 32)), str(path))
            surface = pygame.Surface((800, 600))
            media_rects = []
            height = Draw.message(
                surface,
                700,
                100,
                "Image",
                False,
                ThemeA,
                Fonts.get(15),
                500,
                attachment={"type": "image", "path": str(path)},
                media_rects=media_rects,
            )
            self.assertGreater(height, 180)
            self.assertEqual(len(media_rects), 1)


if __name__ == "__main__":
    unittest.main()
