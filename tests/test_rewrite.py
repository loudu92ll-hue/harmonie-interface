"""Tests unitaires des réécritures de texte et de code."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import rewrite_suite
from harmonie_core import code_generator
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

    def test_code_rewrite_uses_fast_model(self):
        response = {
            "status": "ok",
            "response": "def additionner(a, b):\n    return a + b",
            "model": "llama3.2:1b",
        }
        with patch.object(code_generator, "generate", return_value=response) as fast, patch.object(
            code_generator, "generate_complex"
        ) as complex_model:
            result = code_generator.generate_code(
                "Réécris ce code Python : def additionner(a, b):\n    return a - b"
            )
        self.assertEqual(result["status"], "ok")
        fast.assert_called_once()
        complex_model.assert_not_called()
        self.assertEqual(
            fast.call_args.kwargs["max_tokens"],
            code_generator.CODE_REWRITE_MAX_TOKENS,
        )

    def test_text_suite_rejects_parasite_intro_and_missing_source(self):
        case = next(case for case in rewrite_suite.CASES if case["id"] == "T02")
        bad_status, _ = rewrite_suite.evaluate_case(
            case,
            {"status": "ok", "response": "Je suis Harmonie. Comment allez-vous ?"},
        )
        good_status, _ = rewrite_suite.evaluate_case(
            case,
            {"status": "ok", "response": "Bonjour ! Comment allez-vous ?"},
        )
        self.assertEqual(bad_status, "failed")
        self.assertEqual(good_status, "manual")

    def test_unchanged_text_and_missing_synonym_are_rejected(self):
        case = next(case for case in rewrite_suite.CASES if case["id"] == "T03")
        unchanged_status, _ = rewrite_suite.evaluate_case(
            case,
            {"status": "ok", "response": "Je suis content de te voir."},
        )
        synonym_status, _ = rewrite_suite.evaluate_case(
            case,
            {"status": "ok", "response": "Je suis ravi de te voir."},
        )
        self.assertEqual(unchanged_status, "failed")
        self.assertEqual(synonym_status, "manual")

    def test_creation_allows_harmonie_but_rewrite_rejects_explanation(self):
        creation = next(case for case in rewrite_suite.CASES if case["id"] == "T01")
        rewrite = next(case for case in rewrite_suite.CASES if case["id"] == "T02")
        creation_status, _ = rewrite_suite.evaluate_case(
            creation,
            {"status": "ok", "response": "Bonjour ! Je suis Harmonie, la voix de la paix."},
        )
        rewrite_status, _ = rewrite_suite.evaluate_case(
            rewrite,
            {"status": "ok", "response": "Je ne peux pas réécrire. Voici la correction : Bonjour, comment allez-vous ?"},
        )
        self.assertEqual(creation_status, "manual")
        self.assertEqual(rewrite_status, "failed")

    def test_rewrite_prompt_includes_previous_vocabulary(self):
        prompt = ReasoningEngine().get_enhanced_prompt(
            "Reformule avec un vocabulaire plus riche : je suis content.",
            previous_response="Je suis content.",
        )
        self.assertIn("Réponse précédente", prompt)
        self.assertIn("enrichis le vocabulaire", prompt)
        self.assertIn("sans introduction", prompt)
        self.assertIn("je suis ravi", prompt)


if __name__ == "__main__":
    unittest.main()
