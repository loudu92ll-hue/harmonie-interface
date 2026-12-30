"""Tests unitaires des optimisations locales Harmonie."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_core.compression import compress_text, decompress_text, compression_stats
from harmonie_core.math_engine import MathEngine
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


class CompressionTests(unittest.TestCase):
    def test_roundtrip_and_ratio(self):
        original = "Harmonie " * 100
        payload = compress_text(original)
        self.assertEqual(decompress_text(payload), original)
        stats = compression_stats(original, payload)
        self.assertLess(stats["compressed_bytes"], stats["original_bytes"])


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
