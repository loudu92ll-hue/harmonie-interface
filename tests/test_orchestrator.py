"""Tests du routeur central Harmonie."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_core.orchestrator import Orchestrator


class OrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.orchestrator = Orchestrator()
        self.context = {
            "os": "Windows",
            "ollama": True,
            "tools": ["maths", "code", "voix"],
            "country": None,
        }

    def test_local_math_does_not_call_model(self):
        with patch.object(orchestrator_module, "generate") as fast, patch.object(
            orchestrator_module, "generate_complex"
        ) as complex_model:
            result = self.orchestrator.answer("Calcule 2 + 3 * 4", self.context)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["total_tokens"], 0)
            self.assertIn("14", result["response"])
            fast.assert_not_called()
            complex_model.assert_not_called()

    def test_local_logic(self):
        result = self.orchestrator.answer(
            "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?",
            self.context,
        )
        self.assertEqual(result["solver"], "syllogism")
        self.assertIn("Oui", result["response"])

    def test_environment_does_not_invent_country(self):
        result = self.orchestrator.answer("Dans quel pays te trouves-tu ?", self.context)
        self.assertIn("Je ne sais pas", result["response"])

    def test_local_translation(self):
        result = self.orchestrator.answer("Traduis 'chat' en arabe.", self.context)
        self.assertIn("قطة", result["response"])

    def test_general_question_uses_fast_model(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "Tokyo", "model": "llama3.2:1b"},
        ) as fast, patch.object(orchestrator_module, "generate_complex") as complex_model:
            result = self.orchestrator.answer("Quelle est la capitale du Japon ?", self.context)
            self.assertEqual(result["response"], "Tokyo")
            fast.assert_called_once()
            complex_model.assert_not_called()

    def test_science_uses_complex_model(self):
        with patch.object(orchestrator_module, "generate") as fast, patch.object(
            orchestrator_module,
            "generate_complex",
            return_value={"status": "ok", "response": "diffusion", "model": "qwen3.5:4b"},
        ) as complex_model:
            result = self.orchestrator.answer("Pourquoi le ciel est-il bleu ?", self.context)
            self.assertEqual(result["model"], "qwen3.5:4b")
            complex_model.assert_called_once()
            fast.assert_not_called()

    def test_unavailable_ollama_is_skipped(self):
        result = self.orchestrator.answer(
            "Quelle est la capitale du Japon ?",
            self.context,
            ollama_available=False,
        )
        self.assertEqual(result["status"], "skipped")

    def test_code_route(self):
        with patch.object(
            orchestrator_module,
            "generate_code",
            return_value={"status": "ok", "code": "def add(a, b): return a + b", "total_tokens": 20},
        ) as generate_code:
            result = self.orchestrator.answer(
                "Génère du code Python pour additionner deux nombres",
                self.context,
            )
            self.assertEqual(result["solver"], "code")
            self.assertIn("def add", result["code"])
            generate_code.assert_called_once()

    def test_code_is_skipped_without_ollama(self):
        with patch.object(orchestrator_module, "generate_code") as generate_code:
            result = self.orchestrator.answer(
                "Génère du code Python pour additionner deux nombres",
                self.context,
                ollama_available=False,
            )
            self.assertEqual(result["status"], "skipped")
            generate_code.assert_not_called()


if __name__ == "__main__":
    unittest.main()
