"""Tests des demandes de génération, recherche, analyse et montage multimédias."""
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image

from harmonie_connectors.hybrid_image_generator import HybridImageGenerator
from harmonie_connectors.ollama_client import healthcheck
from harmonie_connectors.vision_analyzer import OllamaVisionAnalyzer
from harmonie_connectors.web_image_search import WebImageSearch
from harmonie_core.media import MediaEngine
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reporting import open_report_in_notepad
from ui.media import validate_image_preview


CASES = [
    {
        "id": "M01",
        "question": "Génère une image d’un chat",
        "solver": "media_image",
        "attachments": 1,
    },
    {
        "id": "M02",
        "question": "Montre une image de la tour Eiffel sur Internet",
        "solver": "media_search",
        "attachments": 1,
    },
    {
        "id": "M03",
        "question": "Analyse cette vidéo locale",
        "solver": "media_video_analysis",
        "attachments": 0,
    },
    {
        "id": "M04",
        "question": "Crée un mini-montage vidéo avec ces deux clips",
        "solver": "media_montage",
        "attachments": 1,
    },
]


class FakeImageGenerator:
    def __init__(self, path):
        self.path = path

    def generate(self, prompt, progress_callback=None):
        return {
            "status": "ok",
            "response": "Image générée localement.",
            "attachment": {"type": "image", "path": str(self.path)},
        }


class FakeWebSearch:
    def __init__(self, path):
        self.path = path

    def search(self, query):
        return {
            "type": "image",
            "path": str(self.path),
            "url": "https://example.com/tour-eiffel.jpg",
            "title": "Tour Eiffel",
        }


class FakeVideoAnalyzer:
    def analyze(self, path):
        return {
            "status": "ok",
            "response": "Analyse vidéo : deux plans et une transition sont visibles.",
        }


class FakeVideoEditor:
    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)

    def create_montage(self, paths, question, output_dir=None):
        destination = Path(output_dir) if output_dir else self.output_dir
        destination.mkdir(parents=True, exist_ok=True)
        output = destination / "mini_montage.mp4"
        output.write_bytes(b"video")
        return {
            "status": "ok",
            "response": "Mini-montage vidéo créé localement.",
            "attachment": {"type": "video", "path": str(output)},
        }


def run_case(case, live=False):
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        image = directory / "image.png"
        first_video = directory / "first.mp4"
        second_video = directory / "second.mp4"
        Image.new("RGB", (32, 32), (100, 150, 200)).save(image)
        first_video.write_bytes(b"video")
        second_video.write_bytes(b"video")
        context = {
            "os": "TestOS",
            "media_path": str(first_video),
            "media_paths": [str(first_video), str(second_video)],
            "output_dir": str(directory / "montage"),
        }
        if live:
            media_engine = MediaEngine(
                image_generator=HybridImageGenerator(),
                web_search=WebImageSearch(output_dir=directory / "internet"),
                vision_analyzer=OllamaVisionAnalyzer(),
            )
        else:
            media_engine = MediaEngine(
                image_generator=FakeImageGenerator(image),
                web_search=FakeWebSearch(image),
                video_analyzer=FakeVideoAnalyzer(),
                video_editor=FakeVideoEditor(directory),
            )
        result = Orchestrator(media_engine=media_engine).answer(
            case["question"],
            context=context,
            ollama_available=False,
        )
        if case["id"] in {"M01", "M02"} and result.get("attachments"):
            result["preview"] = validate_image_preview(result["attachments"][0])
        return result


def evaluate_case(case, result):
    if result.get("status") == "skipped":
        return "skipped", []
    if result.get("status") != "ok":
        return "failed", [result.get("error") or result.get("response") or "réponse erreur"]
    errors = []
    if result.get("solver") != case["solver"]:
        errors.append(f"solver attendu={case['solver']} obtenu={result.get('solver')}")
    if len(result.get("attachments", [])) != case["attachments"]:
        errors.append("nombre de pièces jointes incorrect")
    if not result.get("response", "").strip():
        errors.append("réponse vide")
    if case["id"] in {"M01", "M02"} and result.get("attachments"):
        preview = result.get("preview") or validate_image_preview(result["attachments"][0])
        result["preview"] = preview
        if not preview["valid"]:
            errors.append(f"aperçu UI invalide={preview.get('error')}")
    return ("failed" if errors else "passed"), errors


def run_suite(live=False):
    started = time.time()
    health = healthcheck() if live else {"status": "not_checked"}
    results = []
    for case in CASES:
        case_started = time.time()
        try:
            result = run_case(case, live=live)
            status, errors = evaluate_case(case, result)
        except Exception as error:
            result = {"status": "error", "response": str(error)}
            status, errors = "failed", [str(error)]
        results.append({
            "id": case["id"],
            "question": case["question"],
            "status": status,
            "errors": errors,
            "response": result.get("response", ""),
            "solver": result.get("solver"),
            "attachments": result.get("attachments", []),
            "preview": result.get("preview"),
            "backend": result.get("backend"),
            "attempts": result.get("attempts", []),
            "duration_s": round(time.time() - case_started, 3),
        })
    evaluated = [result for result in results if result["status"] != "skipped"]
    passed = sum(result["status"] == "passed" for result in evaluated)
    return {
        "mode": "live" if live else "mock",
        "health": health,
        "total": len(results),
        "passed": passed,
        "failed": sum(result["status"] == "failed" for result in results),
        "skipped": sum(result["status"] == "skipped" for result in results),
        "success_rate": round(100 * passed / len(evaluated), 1) if evaluated else None,
        "elapsed_s": round(time.time() - started, 3),
        "results": results,
    }


def write_reports(report):
    json_path = ROOT / "media_report.json"
    text_path = ROOT / "media_report.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    success_label = f"{report['success_rate']}%" if report["success_rate"] is not None else "non évaluée"
    lines = [
        "RAPPORT DES SCÉNARIOS MULTIMÉDIAS HARMONIE",
        f"Backend: {report['mode']} | Ollama: {report['health'].get('status', 'inconnu')}",
        f"Total: {report['total']} | Réussis: {report['passed']} | Échecs: {report['failed']} | "
        f"Ignorés: {report['skipped']} | Réussite évaluée: {success_label}",
        f"Temps total: {report['elapsed_s']}s",
        "",
    ]
    for result in report["results"]:
        lines.append(f"{result['id']} | {result['status'].upper()} | Solver: {result['solver']}")
        lines.append(f"  Question: {result['question']}")
        if result["errors"]:
            lines.append(f"  Erreurs: {'; '.join(result['errors'])}")
        if result["status"] == "skipped":
            lines.append(f"  Cause: {result['response'] or 'service optionnel indisponible'}")
        if result["backend"]:
            lines.append(f"  Backend: {result['backend']}")
        if result["attempts"]:
            lines.append(f"  Tentatives: {json.dumps(result['attempts'], ensure_ascii=False)}")
        if result["attachments"]:
            lines.append(f"  Pièces jointes: {json.dumps(result['attachments'], ensure_ascii=False)}")
        if result["preview"]:
            lines.append(f"  Aperçu UI: {json.dumps(result['preview'], ensure_ascii=False)}")
        lines.append(f"  Réponse: {result['response']}")
        lines.append(f"  Durée: {result['duration_s']}s")
        lines.append("")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    command = open_report_in_notepad(text_path)
    print(f"Rapport texte: {text_path}")
    print(f"Rapport JSON: {json_path}")
    print(f"Bloc-notes PowerShell: {command}")
    return text_path, json_path


if __name__ == "__main__":
    report = run_suite(live="--live" in sys.argv)
    write_reports(report)
    print(
        f"Médias {report['mode']}: {report['passed']} réussis | {report['failed']} échecs | "
        f"{report['skipped']} ignorés"
    )
    if report["failed"]:
        raise SystemExit(1)
