"""Tests du routeur central Harmonie."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.blackboard import Blackboard
from harmonie_core.vector_memory import LocalVectorMemory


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

    def test_culture_uses_local_knowledge(self):
        with patch.object(orchestrator_module, "generate") as fast, patch.object(
            orchestrator_module, "generate_complex"
        ) as complex_model:
            result = self.orchestrator.answer("Qui a écrit Les Misérables ?", self.context)
            self.assertEqual(result["solver"], "knowledge")
            self.assertIn("Victor Hugo", result["response"])
            self.assertEqual(result["total_tokens"], 0)
            fast.assert_not_called()
            complex_model.assert_not_called()

    def test_romeo_uses_local_knowledge(self):
        result = self.orchestrator.answer("Qui a écrit Roméo et Juliette ?", self.context)
        self.assertEqual(result["solver"], "knowledge")
        self.assertIn("William Shakespeare", result["response"])

    def test_general_question_uses_fast_model(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "12h", "model": "llama3.2:1b"},
        ) as fast, patch.object(orchestrator_module, "generate_complex") as complex_model:
            result = self.orchestrator.answer("Quelle heure est-il ?", self.context)
            self.assertEqual(result["response"], "12h")
            fast.assert_called_once()
            complex_model.assert_not_called()

    def test_science_uses_complex_model(self):
        question = "Pourquoi le ciel est-il bleu ? Explique le mécanisme physique avec la diffusion Rayleigh et les longueurs d'onde."
        with patch.object(orchestrator_module, "generate") as fast, patch.object(
            orchestrator_module,
            "generate_complex",
            return_value={"status": "ok", "response": "diffusion", "model": "qwen3.5:4b"},
        ) as complex_model:
            result = self.orchestrator.answer(question, self.context)
            self.assertEqual(result["model"], "qwen3.5:4b")
            complex_model.assert_called_once()
            fast.assert_not_called()

    def test_short_science_uses_fast_model(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "diffusion", "model": "llama3.2:1b"},
        ) as fast, patch.object(orchestrator_module, "generate_complex") as complex_model:
            result = self.orchestrator.answer("Pourquoi le ciel est-il bleu ?", self.context)
            self.assertEqual(result["model"], "llama3.2:1b")
            fast.assert_called_once()
            complex_model.assert_not_called()

    def test_rewrite_uses_dedicated_system_prompt(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "Bonjour, comment allez-vous ?", "model": "llama3.2:1b"},
        ) as fast:
            result = self.orchestrator.answer(
                "Réécris cette phrase en corrigeant la grammaire : bonjour comment allez vous ?",
                self.context,
            )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(
            fast.call_args.kwargs["system"],
            self.orchestrator.reasoning.rewrite_system_prompt,
        )

    def test_invalid_grammar_rewrite_uses_local_fallback(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "Je suis heureux d’assister à votre meeting.", "model": "llama3.2:1b"},
        ) as fast:
            result = self.orchestrator.answer(
                "Réécris cette phrase en corrigeant la grammaire : bonjour comment allez vous ?",
                self.context,
            )
        self.assertEqual(result["solver"], "rewrite_local")
        self.assertIn("Bonjour", result["response"])
        self.assertIn("allez-vous", result["response"])
        fast.assert_called_once()

    def test_unchanged_vocabulary_rewrite_uses_local_synonym(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "Je suis content de te voir.", "model": "llama3.2:1b"},
        ):
            result = self.orchestrator.answer(
                "Reformule avec un vocabulaire plus riche : je suis content de te voir.",
                self.context,
            )
        self.assertEqual(result["solver"], "rewrite_local")
        self.assertIn("ravi", result["response"])

    def test_rewrite_uses_and_updates_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = LocalVectorMemory(path=Path(directory) / "memory.json")
            memory.add(
                "Question : Réécris cette phrase : bonjour comment allez vous ?\nRéponse : Bonjour, comment allez-vous ?",
                metadata={"rewrite": True},
            )
            orchestrator = Orchestrator(memory=memory)
            with patch.object(
                orchestrator_module,
                "generate",
                return_value={"status": "ok", "response": "Bonjour, comment allez-vous ?", "model": "llama3.2:1b"},
            ) as fast:
                result = orchestrator.answer(
                    "Réécris cette phrase en corrigeant la grammaire : bonjour comment allez vous ?",
                    self.context,
                )
            self.assertIn("références de style", fast.call_args.args[0])
            self.assertTrue(result["memory_ids"])
            self.assertEqual(len(memory), 2)

    def test_rewrite_transmits_requested_writing_mode(self):
        with patch.object(
            orchestrator_module,
            "generate",
            return_value={"status": "ok", "response": "Je suis ravi de te voir.", "model": "llama3.2:1b"},
        ) as fast:
            self.orchestrator.answer(
                "Reformule avec un vocabulaire plus riche : je suis content de te voir.",
                dict(self.context, writing_mode="poétique"),
            )
        self.assertIn("Mode d’écriture demandé : poétique", fast.call_args.args[0])

    def test_unavailable_ollama_is_skipped(self):
        result = self.orchestrator.answer(
            "Quelle heure est-il ?",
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

    def test_ambiguous_question_requests_clarification(self):
        with patch.object(orchestrator_module, "generate") as fast, patch.object(
            orchestrator_module, "generate_complex"
        ) as complex_model:
            result = self.orchestrator.answer("Et alors ?", self.context)
            self.assertEqual(result["status"], "clarification")
            self.assertEqual(result["uncertainty"], 1.0)
            fast.assert_not_called()
            complex_model.assert_not_called()

    def test_context_can_require_clarification(self):
        context = dict(self.context, require_clarification=True)
        result = self.orchestrator.answer("Quelle heure est-il ?", context)
        self.assertEqual(result["status"], "clarification")

    def test_local_result_contains_blackboard_intent(self):
        result = self.orchestrator.answer("Calcule 2 + 3 * 4", self.context)
        self.assertEqual(result["intent"], "math")
        self.assertIn("context", result["blackboard"])


class BlackboardTests(unittest.TestCase):
    def test_update_and_snapshot(self):
        board = Blackboard({"os": "Windows"})
        board.update({"ollama": True})
        board.begin_question("math")
        board.set_uncertainty(0.4, "contexte partiel")
        snapshot = board.snapshot()
        self.assertEqual(snapshot["context"]["os"], "Windows")
        self.assertTrue(snapshot["context"]["ollama"])
        self.assertEqual(snapshot["intent"], "math")
        self.assertEqual(snapshot["uncertainty"], 0.4)

    def test_uncertainty_is_clamped(self):
        board = Blackboard()
        board.set_uncertainty(2.0, "test")
        self.assertEqual(board.uncertainty, 1.0)
        board.set_uncertainty(-1.0, "test")
        self.assertEqual(board.uncertainty, 0.0)


if __name__ == "__main__":
    unittest.main()
