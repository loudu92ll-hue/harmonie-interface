"""Test de charge Harmonie : 200 questions et 50 requêtes concurrentes."""
import json
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_connectors.comfyui_client import ComfyUIClient
from harmonie_connectors.ollama_client import DEFAULT_MODEL, healthcheck
from harmonie_connectors.vision_analyzer import OllamaVisionAnalyzer
from harmonie_connectors.web_image_search import WebImageSearch
from harmonie_core.media import MediaEngine
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reporting import open_report_in_notepad
from harmonie_core.vector_memory import LocalVectorMemory


TOTAL_QUESTIONS = 200
CONCURRENT_WORKERS = TOTAL_QUESTIONS // 4


def run_concurrent(orchestrator, questions, context, workers=CONCURRENT_WORKERS):
    started = time.time()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(orchestrator.answer, question, context=context, ollama_available=True)
            for question in questions
        ]
        results = [future.result() for future in futures]
    return results, time.time() - started


class StressTests(unittest.TestCase):
    def test_200_questions_with_50_simultaneous_workers(self):
        orchestrator = Orchestrator()
        active = 0
        maximum_active = 0
        lock = threading.Lock()

        def fake_generate(prompt, **kwargs):
            nonlocal active, maximum_active
            with lock:
                active += 1
                maximum_active = max(maximum_active, active)
            try:
                time.sleep(0.02)
                return {
                    "status": "ok",
                    "response": f"Réponse locale à : {prompt}",
                    "model": DEFAULT_MODEL,
                    "total_tokens": 4,
                }
            finally:
                with lock:
                    active -= 1

        questions = [f"Dis bonjour requête {index}" for index in range(TOTAL_QUESTIONS)]
        context = {"os": "Test", "ollama": True, "tools": ["maths", "code", "voix"]}
        with patch.object(orchestrator_module, "generate", side_effect=fake_generate):
            results, elapsed = run_concurrent(orchestrator, questions, context)
        self.assertEqual(len(results), TOTAL_QUESTIONS)
        self.assertTrue(all(result["status"] == "ok" for result in results))
        self.assertTrue(all(result["schema_valid"] for result in results))
        self.assertGreater(maximum_active, 1)
        self.assertLessEqual(maximum_active, CONCURRENT_WORKERS)
        print(
            f"Stress mock: {len(results)} questions | workers={CONCURRENT_WORKERS} | "
            f"pic_concurrent={maximum_active} | temps={elapsed:.3f}s"
        )


def write_report(report, open_notepad=True):
    path = ROOT / "stress_report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    command = open_report_in_notepad(path, interactive=open_notepad)
    print(f"Rapport: {path}")
    print(f"Bloc-notes PowerShell: {command}")
    return path


def run_live_stress():
    health = healthcheck()
    orchestrator = Orchestrator(
        memory=LocalVectorMemory(),
        media_engine=MediaEngine(
            image_generator=ComfyUIClient(),
            web_search=WebImageSearch(),
            vision_analyzer=OllamaVisionAnalyzer(),
        ),
    )
    context = {
        "os": "Live",
        "ollama": health.get("status") == "ok",
        "tools": ["maths", "code", "voix", "images"],
    }
    questions = [f"Dis bonjour requête {index}" for index in range(TOTAL_QUESTIONS)]
    results, elapsed = run_concurrent(orchestrator, questions, context)
    media_questions = [
        "Génère une image d’un paysage français",
        "Montre une image de la tour Eiffel sur Internet",
        "Ouvre une vidéo locale",
    ]
    media_results = [orchestrator.answer(question, context=context) for question in media_questions]
    report = {
        "mode": "live",
        "ollama": health,
        "questions": TOTAL_QUESTIONS,
        "workers": CONCURRENT_WORKERS,
        "elapsed_s": round(elapsed, 3),
        "ok": sum(result["status"] == "ok" for result in results),
        "errors": sum(result["status"] == "error" for result in results),
        "media": [
            {"question": question, "status": result["status"], "response": result["response"]}
            for question, result in zip(media_questions, media_results)
        ],
        "results": results,
    }
    write_report(report)
    return report


if __name__ == "__main__":
    if "--live" in sys.argv:
        run_live_stress()
    elif "--report" in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(StressTests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful():
            raise SystemExit(1)
        write_report({"mode": "mock", "questions": TOTAL_QUESTIONS, "workers": CONCURRENT_WORKERS, "status": "ok"})
    else:
        unittest.main()
