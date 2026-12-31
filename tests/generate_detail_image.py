"""Génération d’une image détaillée avec un budget maximal de 240 secondes."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image

from harmonie_connectors.hybrid_image_generator import HybridImageGenerator
from harmonie_core.reporting import open_report_in_notepad


MAX_DURATION_S = 240
PROMPT = (
    "An elderly Moroccan man wearing an elegant white traditional djellaba, "
    "standing in a vast golden desert under a starry night sky, intricate fabric folds, "
    "silver beard, weathered face, sand dunes, Milky Way, thousands of stars, "
    "cinematic moonlight, hyper-detailed, realistic, sharp focus, rich textures"
)


def main():
    started = time.time()
    result = HybridImageGenerator(timeout=MAX_DURATION_S).generate(PROMPT)
    report = {
        "prompt": PROMPT,
        "max_duration_s": MAX_DURATION_S,
        "elapsed_s": round(time.time() - started, 3),
        "result": result,
    }
    if result.get("status") == "ok":
        attachment = result["attachment"]
        path = Path(attachment["path"])
        with Image.open(path) as image:
            report["preview"] = {"valid": True, "width": image.width, "height": image.height}
        if "--no-open" not in sys.argv:
            try:
                Image.open(path).show()
                report["opened_locally"] = True
            except Exception as error:
                report["opened_locally"] = False
                report["opening_error"] = str(error)
    json_path = ROOT / "detail_image_report.json"
    text_path = ROOT / "detail_image_report.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "RAPPORT DE GÉNÉRATION D’IMAGE DÉTAILLÉE HARMONIE",
        f"Budget maximal: {MAX_DURATION_S} secondes | Durée réelle: {report['elapsed_s']}s",
        f"Statut: {result.get('status')} | Backend: {result.get('backend', 'n/d')}",
        f"Prompt: {PROMPT}",
        f"Tentatives: {json.dumps(result.get('attempts', []), ensure_ascii=False)}",
        f"Aperçu: {json.dumps(report.get('preview'), ensure_ascii=False)}",
    ]
    if result.get("status") == "ok":
        lines.append(f"Image: {result['attachment']['path']}")
    else:
        lines.append(f"Erreur: {result.get('error')}")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    command = open_report_in_notepad(text_path)
    print(f"Rapport texte: {text_path}")
    print(f"Rapport JSON: {json_path}")
    print(f"Bloc-notes PowerShell: {command}")
    if result.get("status") == "ok":
        print(f"Image générée: {result['attachment']['path']}")
        return 0
    print(f"Échec: {result.get('error')}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
