"""Analyse d’images locales avec un modèle de vision Ollama optionnel."""
import base64
import os
from pathlib import Path

from harmonie_connectors.ollama_client import generate, healthcheck


class OllamaVisionAnalyzer:
    def __init__(self, model: str = None):
        self.model = model or os.environ.get("HARMONIE_VISION_MODEL", "llava")

    def analyze(self, image_path: str) -> dict:
        path = Path(image_path).expanduser().resolve()
        if not path.is_file() or path.suffix.casefold() not in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}:
            return {"status": "error", "error": "Image locale invalide."}
        health = healthcheck()
        if health.get("status") != "ok" or self.model not in health.get("model_list", []):
            return {"status": "skipped", "error": f"Modèle de vision {self.model} indisponible."}
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return generate(
            "Décris précisément cette image en français, sans inventer de détails.",
            model=self.model,
            images=[encoded],
            max_tokens=256,
        )
