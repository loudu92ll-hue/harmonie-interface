"""Tests des briques structurées, vectorielles et multimédias."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_connectors.comfyui_client import ComfyUIClient
from harmonie_connectors.web_image_search import WebImageSearch, clean_query
from harmonie_core.media import MediaEngine, detect_media_request, media_uri
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reporting import open_report_in_notepad
from harmonie_core.structured_output import parse_markdown, validate_markdown_tables, validate_response_payload
from harmonie_core.vector_memory import LocalVectorMemory


class FakeResponse:
    def __init__(self, data=None, content=b"", content_type="image/jpeg"):
        self._data = data or {}
        self.content = content
        self.headers = {"content-type": content_type}

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


class FakeImageGenerator:
    def generate(self, prompt):
        return {
            "status": "ok",
            "attachment": {"type": "image", "path": "/tmp/harmonie-test.png"},
        }


class ExtendedTests(unittest.TestCase):
    def test_markdown_table_is_structured(self):
        blocks = parse_markdown("## Tableau\n| Nom | Valeur |\n|---|---:|\n| Alpha | 12 |")
        self.assertEqual([block["type"] for block in blocks], ["heading", "table"])
        self.assertEqual(blocks[1]["rows"], [["Alpha", "12"]])

    def test_markdown_table_validation_rejects_blank_headers(self):
        validation = validate_markdown_tables("|   | 1 |\n| --- | --- |\n| 1 | 2 |")
        self.assertFalse(validation["valid"])
        self.assertTrue(validation["errors"])

    def test_image_query_is_cleaned(self):
        self.assertEqual(clean_query("Montre une image de la tour Eiffel sur Internet"), "tour Eiffel")

    def test_response_schema_accepts_https_media(self):
        payload = {
            "status": "ok",
            "response": "Image",
            "solver": "media",
            "attachments": [{"type": "image", "url": "https://example.com/image.jpg"}],
        }
        self.assertTrue(validate_response_payload(payload)["valid"])

    def test_response_schema_rejects_arbitrary_url(self):
        payload = {
            "status": "ok",
            "response": "Image",
            "attachments": [{"type": "image", "url": "file:///etc/passwd"}],
        }
        self.assertFalse(validate_response_payload(payload)["valid"])

    def test_vector_memory_persists_and_searches(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            memory = LocalVectorMemory(path=path, dimension=64)
            first = memory.add("La capitale de la France est Paris")
            memory.add("Recette de pâtes à la tomate")
            results = memory.search("capitale France", threshold=-1.0)
            self.assertEqual(results[0]["id"], first["id"])
            self.assertEqual(len(LocalVectorMemory(path=path, dimension=64)), 2)

    def test_media_request_detection(self):
        self.assertEqual(detect_media_request("Génère une image d’un chat"), "image_generate")
        self.assertEqual(detect_media_request("Montre une image sur Internet"), "image_search")
        self.assertEqual(detect_media_request("Ouvre une vidéo"), "video_open")
        self.assertEqual(detect_media_request("Analyse cette vidéo locale"), "video_analyze")
        self.assertEqual(detect_media_request("Crée un mini-montage vidéo"), "video_montage")

    def test_video_features_have_explicit_fallbacks(self):
        engine = MediaEngine()
        analysis = engine.solve("Analyse cette vidéo locale", context={"media_path": "clip.mp4"})
        montage = engine.solve("Crée un mini-montage vidéo", context={"media_paths": ["a.mp4", "b.mp4"]})
        self.assertEqual(analysis["status"], "skipped")
        self.assertEqual(montage["status"], "skipped")

    def test_media_engine_has_explicit_fallback(self):
        result = MediaEngine().solve("Génère une image d’un chat")
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["solver"], "media_image")

    def test_media_engine_uses_injected_generator(self):
        engine = MediaEngine(image_generator=FakeImageGenerator())
        result = engine.solve("Génère une image d’un chat")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["attachments"][0]["type"], "image")

    def test_orchestrator_returns_media_attachment(self):
        orchestrator = Orchestrator(media_engine=MediaEngine(image_generator=FakeImageGenerator()))
        result = orchestrator.answer("Génère une image d’un chat")
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["solver"], "media_image")

    def test_web_image_search_downloads_only_images(self):
        api_data = {
            "query": {
                "pages": {
                    "1": {
                        "index": 1,
                        "title": "Chat",
                        "imageinfo": [{"thumburl": "https://example.com/chat.jpg"}],
                    }
                }
            }
        }
        with tempfile.TemporaryDirectory() as directory, patch(
            "harmonie_connectors.web_image_search.httpx.get",
            side_effect=[FakeResponse(api_data), FakeResponse(content=b"image")],
        ):
            attachment = WebImageSearch(output_dir=Path(directory)).search("chat")
            self.assertEqual(attachment["type"], "image")
            self.assertTrue(Path(attachment["path"]).is_file())

    def test_web_image_search_retries_without_bitmap_filter(self):
        empty = {"query": {"pages": {}}}
        api_data = {
            "query": {
                "pages": {
                    "1": {
                        "index": 1,
                        "title": "Tour Eiffel",
                        "imageinfo": [{"thumburl": "https://example.com/tour.jpg"}],
                    }
                }
            }
        }
        with tempfile.TemporaryDirectory() as directory, patch(
            "harmonie_connectors.web_image_search.httpx.get",
            side_effect=[FakeResponse(empty), FakeResponse(api_data), FakeResponse(content=b"image")],
        ):
            attachment = WebImageSearch(output_dir=Path(directory)).search("tour Eiffel")
            self.assertEqual(attachment["title"], "Tour Eiffel")

    def test_comfyui_rejects_non_loopback_address(self):
        with self.assertRaises(ValueError):
            ComfyUIClient(base_url="http://192.168.1.10:8188")

    def test_local_media_uri_requires_allowed_file(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "clip.mp4"
            video.write_bytes(b"video")
            self.assertTrue(media_uri({"type": "video", "path": str(video)}).startswith("file://"))
            with self.assertRaises(ValueError):
                media_uri({"type": "file", "path": str(Path(directory) / "secret.txt")})

    def test_notepad_report_opens_on_windows(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "rapport.txt"
            report.write_text("rapport", encoding="utf-8")
            with patch("harmonie_core.reporting.platform.system", return_value="Windows"), patch(
                "harmonie_core.reporting.subprocess.run"
            ) as run:
                command = open_report_in_notepad(report)
            run.assert_called_once()
            self.assertIn("notepad.exe", command)

    def test_streaming_orchestrator_accumulates_fragments(self):
        events = [
            {"type": "delta", "response": "Bonjour"},
            {"type": "delta", "response": " !"},
            {
                "type": "done",
                "result": {"status": "ok", "response": "", "total_tokens": 2, "model": "llama3.2:1b"},
            },
        ]
        with patch.object(orchestrator_module, "generate_stream", return_value=iter(events)):
            streamed = list(Orchestrator().answer_stream("Dis bonjour"))
        self.assertEqual(streamed[-1]["result"]["response"], "Bonjour !")
        self.assertTrue(streamed[-1]["result"]["schema_valid"])


if __name__ == "__main__":
    unittest.main()
