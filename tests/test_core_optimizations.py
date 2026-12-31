"""Tests unitaires des optimisations locales Harmonie."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_core.compression import compress_text, decompress_text, compression_stats
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.reliability import evaluate_response
import harmonie_connectors.ollama_client as ollama_client


class MathEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = MathEngine()

    def test_linear_equation(self):
        result = self.engine.solve("Résolue l'équation : 2x + 5 = 15")
        self.assertIsNotNone(result)
        self.assertEqual(result["method"], "linear_equation")
        self.assertIn("x = 5", result["response"])

    def test_arithmetic(self):
        result = self.engine.solve("Calcule 2 + 3 * 4")
        self.assertIsNotNone(result)
        self.assertEqual(result["solution"], 14)

    def test_geometric_sequence(self):
        result = self.engine.solve("Quel est le prochain nombre : 2, 4, 8, 16, ?")
        self.assertIsNotNone(result)
        self.assertEqual(result["solution"], 32)

    def test_time_conversion(self):
        result = self.engine.solve("Combien de secondes dans une heure ?")
        self.assertIsNotNone(result)
        self.assertEqual(result["solution"], 3600)

    def test_unsupported_question(self):
        self.assertIsNone(self.engine.solve("Quelle est la capitale du Japon ?"))


class LogicEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = LogicEngine()

    def test_felix_syllogism(self):
        result = self.engine.solve(
            "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?"
        )
        self.assertIsNotNone(result)
        self.assertTrue(result["valid"])
        self.assertIn("Oui", result["response"])

    def test_socrates_syllogism(self):
        result = self.engine.solve(
            "Si tous les humains sont mortels et Socrate est humain, Socrate est-il mortel ?"
        )
        self.assertIsNotNone(result)
        self.assertTrue(result["valid"])

    def test_unsupported_question(self):
        self.assertIsNone(self.engine.solve("Quelle est la capitale de la France ?"))


class EnvironmentEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = EnvironmentEngine()
        self.context = {"os": "Windows", "ollama": True, "tools": ["maths", "code", "voix"]}

    def test_country_is_not_invented(self):
        result = self.engine.solve("Dans quel pays te trouves-tu ?", self.context)
        self.assertIn("Je ne sais pas", result["response"])

    def test_tools_come_from_context(self):
        result = self.engine.solve("Quels outils as-tu à ta disposition ?", self.context)
        self.assertIn("maths", result["response"])
        self.assertIn("voix", result["response"])

    def test_ollama_status(self):
        result = self.engine.solve("Es-tu connectée à Ollama ?", self.context)
        self.assertIn("Oui", result["response"])


class TranslationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = TranslationEngine()

    def test_common_translations(self):
        cases = [
            ("Traduis 'bonjour' en japonais.", "konnichiwa"),
            ("Comment dit-on 'merci' en espagnol ?", "gracias"),
            ("Traduis 'chat' en arabe.", "قطة"),
        ]
        for question, expected in cases:
            with self.subTest(question=question):
                result = self.engine.solve(question)
                self.assertIsNotNone(result)
                self.assertIn(expected, result["response"])


class CompressionTests(unittest.TestCase):
    def test_roundtrip_and_ratio(self):
        original = "Harmonie " * 100
        payload = compress_text(original)
        self.assertEqual(decompress_text(payload), original)
        stats = compression_stats(original, payload)
        self.assertLess(stats["compressed_bytes"], stats["original_bytes"])


class ReliabilityScoringTests(unittest.TestCase):
    def test_correct_response(self):
        case = {"any_of": ["tokyo"]}
        self.assertTrue(evaluate_response(case, "La capitale est Tokyo."))

    def test_forbidden_response(self):
        case = {"any_of": ["oui"], "forbidden": ["non"]}
        self.assertFalse(evaluate_response(case, "Non, ce n'est pas ça."))

    def test_manual_response_is_pending(self):
        self.assertIsNone(evaluate_response({"manual": True}, "Réponse à évaluer"))

    def test_error_is_incorrect(self):
        self.assertFalse(evaluate_response({}, "", status="error"))

    def test_manual_error_remains_pending(self):
        self.assertIsNone(evaluate_response({"manual": True}, "", status="error"))


class EnvironmentContextTests(unittest.TestCase):
    def test_environment_context_is_injected(self):
        engine = ReasoningEngine()
        question = "Es-tu connectée à Ollama ?"
        self.assertEqual(engine.analyze_question(question), "env")
        prompt = engine.get_enhanced_prompt(question, environment="OS=Windows; Ollama=ok")
        self.assertIn("Contexte réel", prompt)
        self.assertIn("Ollama=ok", prompt)

    def test_context_is_not_added_to_general_questions(self):
        engine = ReasoningEngine()
        prompt = engine.get_enhanced_prompt(
            "Quelle est la capitale du Japon ?",
            environment="OS=Windows; Ollama=ok",
        )
        self.assertNotIn("Contexte réel", prompt)


class ModelRoutingTests(unittest.TestCase):
    def setUp(self):
        self.engine = ReasoningEngine()

    def test_science_uses_complex_model_and_budget(self):
        question = "Pourquoi le ciel est-il bleu ? Explique le mécanisme physique avec la diffusion Rayleigh et les longueurs d'onde."
        self.assertEqual(self.engine.analyze_question(question), "science")
        self.assertTrue(self.engine.requires_complex_model(question))
        self.assertGreaterEqual(self.engine.get_token_budget(question), 256)

    def test_complex_categories(self):
        for question in [
            "Explique ce qu'est une API REST en détaillant les méthodes HTTP, les codes de statut et la sérialisation JSON.",
            "Qu'est-ce que la liberté ? Discute la définition, les arguments philosophiques et les limites de ce concept.",
        ]:
            with self.subTest(question=question):
                self.assertTrue(self.engine.requires_complex_model(question))

    def test_short_complex_questions_use_fast_model_and_reduced_budget(self):
        for question in [
            "Explique la gravitation",
            "Pourquoi le ciel est-il bleu ?",
            "Qu'est-ce que la liberté ?",
            "Explique ce qu'est une API REST.",
        ]:
            with self.subTest(question=question):
                self.assertFalse(self.engine.requires_complex_model(question))
                self.assertLessEqual(self.engine.get_token_budget(question), 128)

    def test_creative_uses_fast_model(self):
        self.assertFalse(self.engine.requires_complex_model("Raconte-moi une blague."))

    def test_general_question_stays_on_fast_model(self):
        self.assertFalse(self.engine.requires_complex_model("Quelle est la capitale du Japon ?"))


class ComplexModelFallbackTests(unittest.TestCase):
    def test_fallback_when_complex_model_is_not_installed(self):
        with patch.object(
            ollama_client,
            "healthcheck",
            return_value={"status": "ok", "model_list": [ollama_client.DEFAULT_MODEL]},
        ), patch.object(
            ollama_client,
            "generate",
            return_value={"status": "ok", "response": "fallback"},
        ) as fake_generate:
            result = ollama_client.generate_complex("test")
            self.assertTrue(result["fallback_to_default"])
            self.assertEqual(
                fake_generate.call_args.kwargs["model"],
                ollama_client.DEFAULT_MODEL,
            )

    def test_fallback_after_complex_model_error(self):
        with patch.object(
            ollama_client,
            "healthcheck",
            return_value={"status": "ok", "model_list": [ollama_client.COMPLEX_MODEL]},
        ), patch.object(
            ollama_client,
            "generate",
            side_effect=[{"status": "error"}, {"status": "ok", "response": "fallback"}],
        ) as fake_generate:
            result = ollama_client.generate_complex("test")
            self.assertEqual(fake_generate.call_count, 2)
            self.assertTrue(result["fallback_to_default"])


    def test_timeout_does_not_trigger_fallback(self):
        with patch.object(
            ollama_client,
            "healthcheck",
            return_value={"status": "ok", "model_list": [ollama_client.COMPLEX_MODEL]},
        ), patch.object(
            ollama_client,
            "generate",
            return_value={"status": "error", "error": "Timeout"},
        ) as fake_generate:
            result = ollama_client.generate_complex("test")
            self.assertEqual(result["error"], "Timeout")
            fake_generate.assert_called_once()
            self.assertNotIn("fallback_to_default", result)


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {
            "response": "réponse compressée",
            "prompt_eval_count": 12,
            "eval_count": 8,
            "eval_duration": 2_000_000_000,
        }


class FakeClient:
    is_closed = False

    def __init__(self):
        self.calls = 0

    def post(self, url, json, timeout):
        self.calls += 1
        return FakeResponse()


class OllamaCacheTests(unittest.TestCase):
    def setUp(self):
        self.previous_client = ollama_client._client
        ollama_client.clear_cache()
        self.fake_client = FakeClient()
        ollama_client._client = self.fake_client

    def tearDown(self):
        ollama_client._client = self.previous_client
        ollama_client.clear_cache()

    def test_second_request_uses_compressed_cache(self):
        first = ollama_client.generate("test", max_tokens=64)
        second = ollama_client.generate("test", max_tokens=64)
        self.assertFalse(first["cache_hit"])
        self.assertTrue(second["cache_hit"])
        self.assertEqual(first["response"], second["response"])
        self.assertEqual(second["total_tokens"], 0)
        self.assertEqual(self.fake_client.calls, 1)
        info = ollama_client.cache_info()
        self.assertEqual(info["hits"], 1)
        self.assertEqual(info["misses"], 1)


if __name__ == "__main__":
    unittest.main()
