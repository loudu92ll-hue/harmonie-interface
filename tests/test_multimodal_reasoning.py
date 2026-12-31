"""Tests du scénario perception, GraphRAG, priors et plan validé."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_core.action_plan import OutlinesPlanValidator, validate_action_plan
from harmonie_core.graph_rag import GraphRAGMemory
from harmonie_core.media import MediaEngine
from harmonie_core.multimodal_reasoner import MultimodalReasoner


class FakeVisionAnalyzer:
    def __init__(self):
        self.path = None

    def analyze(self, path):
        self.path = path
        return {
            "status": "ok",
            "response": "Schéma technique : ventilateur bloqué et capteur de température déconnecté.",
            "uncertainty": 0.2,
        }


class FakePlanGenerator:
    def __init__(self, plan):
        self.plan = plan
        self.prompt = None

    def __call__(self, prompt):
        self.prompt = prompt
        return {"status": "ok", "response": json.dumps(self.plan, ensure_ascii=False)}


class RecordingOutlinesValidator:
    def __init__(self):
        self.called = False

    def __call__(self, plan):
        self.called = True
        return {"valid": True, "errors": []}


def valid_plan():
    return {
        "objective": "Rétablir la supervision du système",
        "actions": [
            {
                "step": 1,
                "description": "Vérifier le capteur et le ventilateur",
                "verification": "Mesurer la température après intervention",
            },
            {
                "step": 2,
                "description": "Contrôler l’alimentation",
                "verification": "Confirmer la tension avant redémarrage",
            },
        ],
        "safety_check": "Aucune commande destructive",
        "uncertainty": 0.5,
    }


class MultimodalReasoningTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.image = self.directory / "schema.png"
        self.image.write_bytes(b"image")
        self.vision = FakeVisionAnalyzer()
        self.generator = FakePlanGenerator(valid_plan())
        self.outlines = RecordingOutlinesValidator()
        self.reasoner = MultimodalReasoner(
            vision_analyzer=self.vision,
            graph_rag=GraphRAGMemory(),
            plan_generator=self.generator,
            plan_validator=OutlinesPlanValidator(validator=self.outlines),
        )

    def tearDown(self):
        self.temporary.cleanup()

    def test_graph_rag_retrieves_related_knowledge(self):
        results = GraphRAGMemory().query("ventilateur capteur température surchauffe")
        self.assertIn("refroidissement", [result["id"] for result in results])
        first = next(result for result in results if result["id"] == "refroidissement")
        self.assertIn("Alimentation électrique", first["related"])

    def test_action_plan_rejects_dangerous_operation(self):
        plan = valid_plan()
        plan["actions"][0]["description"] = "Exécuter rm -rf /"
        self.assertFalse(validate_action_plan(plan)["valid"])
        self.assertTrue(validate_action_plan(valid_plan())["valid"])

    def test_reasoner_combines_perception_graph_and_priors(self):
        result = self.reasoner.analyze(str(self.image), "Le système surchauffe. Propose une correction structurée.")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["solver"], "multimodal_reasoner")
        self.assertIn("refroidissement", result["graph_sources"])
        self.assertGreaterEqual(result["priors"]["graph_support"], 1)
        self.assertTrue(self.outlines.called)
        self.assertIn("GraphRAG", self.generator.prompt)
        self.assertIn("capteur", self.generator.prompt)
        self.assertEqual(len(result["plan"]["actions"]), 2)

    def test_reasoner_rejects_invalid_plan(self):
        plan = valid_plan()
        del plan["actions"][0]["verification"]
        reasoner = MultimodalReasoner(
            vision_analyzer=self.vision,
            plan_generator=FakePlanGenerator(plan),
        )
        result = reasoner.analyze(str(self.image), "Analyse le schéma")
        self.assertEqual(result["status"], "error")
        self.assertFalse(result["validation"]["valid"])

    def test_media_engine_routes_multimodal_reasoner(self):
        engine = MediaEngine(vision_analyzer=self.vision, reasoner=self.reasoner)
        result = engine.solve("Analyse cette image locale", context={"image_path": str(self.image)})
        self.assertEqual(result["status"], "ok")
        self.assertIn("plan", result)
        self.assertEqual(result["solver"], "multimodal_reasoner")

    def test_video_requires_a_frame(self):
        video = self.directory / "flux.mp4"
        video.write_bytes(b"video")
        result = self.reasoner.analyze(str(video), "Analyse le flux")
        self.assertEqual(result["status"], "clarification")


if __name__ == "__main__":
    unittest.main()
