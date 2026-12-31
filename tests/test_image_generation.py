"""Tests du routeur hybride de génération d’images."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image

from harmonie_connectors.automatic1111_client import Automatic1111Client
from harmonie_connectors.comfyui_client import ComfyUIClient
from harmonie_connectors.hybrid_image_generator import HybridImageGenerator


class FakeBackend:
    def __init__(self, name, result):
        self.name = name
        self.result = result
        self.calls = 0

    def generate(self, prompt, progress_callback=None):
        self.calls += 1
        return self.result


class ImageGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.image = Path(self.temporary.name) / "image.png"
        Image.new("RGB", (16, 16), (20, 40, 60)).save(self.image)

    def tearDown(self):
        self.temporary.cleanup()

    def test_hybrid_falls_back_to_next_backend(self):
        first = FakeBackend("comfyui", {"status": "skipped", "error": "checkpoint absent"})
        second = FakeBackend(
            "automatic1111",
            {"status": "ok", "attachment": {"type": "image", "path": str(self.image)}},
        )
        result = HybridImageGenerator(backends=[first, second]).generate("un chat")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["backend"], "automatic1111")
        self.assertEqual(len(result["attempts"]), 2)
        self.assertEqual(first.calls, 1)
        self.assertEqual(second.calls, 1)

    def test_hybrid_tries_after_backend_error(self):
        first = FakeBackend("comfyui", {"status": "error", "error": "indisponible"})
        second = FakeBackend(
            "diffusers",
            {"status": "ok", "attachment": {"type": "image", "path": str(self.image)}},
        )
        result = HybridImageGenerator(backends=[first, second]).generate("un chat")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["backend"], "diffusers")

    def test_hybrid_reports_all_attempts_when_unavailable(self):
        first = FakeBackend("comfyui", {"status": "skipped", "error": "checkpoint absent"})
        second = FakeBackend("diffusers", {"status": "skipped", "error": "dépendance absente"})
        result = HybridImageGenerator(backends=[first, second]).generate("un chat")
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(len(result["attempts"]), 2)
        self.assertIn("checkpoint absent", result["attempts"][0]["error"])

    def test_hybrid_enforces_total_budget(self):
        class SlowBackend(FakeBackend):
            def generate(self, prompt, progress_callback=None):
                time.sleep(0.03)
                return self.result

        backend = SlowBackend(
            "comfyui",
            {"status": "ok", "attachment": {"type": "image", "path": str(self.image)}},
        )
        result = HybridImageGenerator(backends=[backend], timeout=0.01).generate("un chat")
        self.assertEqual(result["status"], "error")
        self.assertIn("Délai maximal", result["attempts"][0]["error"])

    def test_comfyui_checkpoint_uses_filename_and_backend_name(self):
        client = ComfyUIClient(checkpoint=r"C:\\modeles\\sd15.safetensors")
        self.assertEqual(client.name, "comfyui")
        self.assertEqual(client.checkpoint, "sd15.safetensors")

    def test_comfyui_uses_configured_resolution_and_steps(self):
        client = ComfyUIClient(checkpoint="modele.safetensors", steps=16, width=512, height=512)
        workflow = client._workflow("un chat")
        self.assertEqual(workflow["5"]["inputs"]["steps"], 16)
        self.assertEqual(workflow["4"]["inputs"]["width"], 512)
        self.assertEqual(workflow["4"]["inputs"]["height"], 512)

    def test_automatic1111_rejects_non_loopback_url(self):
        with self.assertRaises(ValueError):
            Automatic1111Client(base_url="http://192.168.1.10:7860")


if __name__ == "__main__":
    unittest.main()
