"""Tests unitaires des réécritures de texte et de code."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import rewrite_suite
from harmonie_core.code_generator import is_code_request, is_code_rewrite_request
from harmonie_core.reasoning_engine import ReasoningEngine


class RewriteTests(unittest.TestCase):
    def test_code_rewrite_requests_are_routed(self):
        question = "Réécris ce code Python en corrigeant le défaut de calcul"
        self.assertTrue(is_code_request(question))
        self.assertTrue(is_code_rewrite_request(question))

    def test_static_behavior_check_rejects_wrong_operator(self):
        correct = "def additionner(a, b):\n    return a + b"
        incorrect = "def additionner(a, b):\n    return a - b"
        self.assertTrue(rewrite_suite.check_code_behavior(correct, "additionner", [5, 10], 15))
        self.assertFalse(rewrite_suite.check_code_behavior(incorrect, "additionner", [5, 10], 15))

    def test_rewrite_prompt_includes_previous_vocabulary(self):
        prompt = ReasoningEngine().get_enhanced_prompt(
            "Reformule avec un vocabulaire plus riche : je suis content.",
            previous_response="Je suis content.",
        )
        self.assertIn("Réponse précédente", prompt)
        self.assertIn("enrichissant le vocabulaire", prompt)


if __name__ == "__main__":
    unittest.main()
