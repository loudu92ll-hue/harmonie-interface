"""Tests de la grille de la zone de saisie Harmonie."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ui.layout import input_layout, CONTROL_HEIGHT, CONTROL_GAP, SIDE_MARGIN


def right(rect):
    return rect[0] + rect[2]


def bottom(rect):
    return rect[1] + rect[3]


class InputLayoutTests(unittest.TestCase):
    def test_controls_have_same_height_and_alignment(self):
        for width, height in [(800, 600), (1000, 700), (1200, 800)]:
            with self.subTest(width=width, height=height):
                rects = input_layout(width, height)
                controls = [rects["input"], rects["mic"], rects["enter"], rects["send"]]
                self.assertTrue(all(rect[3] == CONTROL_HEIGHT for rect in controls))
                self.assertTrue(all(rect[1] == controls[0][1] for rect in controls))

    def test_spacing_and_right_margin(self):
        rects = input_layout(1000, 700)
        self.assertEqual(rects["mic"][0] - right(rects["input"]), CONTROL_GAP)
        self.assertEqual(rects["enter"][0] - right(rects["mic"]), CONTROL_GAP)
        self.assertEqual(rects["send"][0] - right(rects["enter"]), CONTROL_GAP)
        self.assertEqual(1000 - right(rects["send"]), SIDE_MARGIN)

    def test_no_overlap_with_status(self):
        for height in [600, 700, 800]:
            with self.subTest(height=height):
                rects = input_layout(1000, height)
                self.assertGreaterEqual(rects["status"][1], bottom(rects["input"]))

    def test_input_remains_visible_at_minimum_size(self):
        rects = input_layout(800, 600)
        self.assertGreater(rects["input"][2], 0)
        self.assertLessEqual(right(rects["send"]), 800)


if __name__ == "__main__":
    unittest.main()
