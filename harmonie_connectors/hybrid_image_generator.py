"""Routeur hybride pour la génération d’images locales."""
import os
import time
from pathlib import Path
from typing import Optional

from harmonie_connectors.automatic1111_client import Automatic1111Client
from harmonie_connectors.comfyui_client import ComfyUIClient
from harmonie_connectors.diffusers_generator import DiffusersImageGenerator


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


def valid_image_attachment(attachment) -> bool:
    if not isinstance(attachment, dict) or attachment.get("type") != "image":
        return False
    path = attachment.get("path")
    if path:
        local_path = Path(path).expanduser()
        return local_path.is_file() and local_path.suffix.casefold() in IMAGE_SUFFIXES
    url = attachment.get("url")
    return isinstance(url, str) and url.startswith(("https://", "http://"))


class HybridImageGenerator:
    def __init__(self, backends=None, timeout: Optional[float] = None):
        self.timeout = float(timeout if timeout is not None else os.environ.get("HARMONIE_IMAGE_TIMEOUT", "240"))
        if self.timeout <= 0:
            raise ValueError("Le budget de génération doit être positif.")
        if backends is None:
            backends = [ComfyUIClient(), Automatic1111Client()]
            if os.environ.get("HARMONIE_ENABLE_DIFFUSERS", "0") == "1":
                backends.append(DiffusersImageGenerator())
        self.backends = backends

    def generate(self, prompt: str, progress_callback=None) -> dict:
        attempts = []
        started = time.time()
        backend_budget = self.timeout / max(1, len(self.backends))
        for backend in self.backends:
            name = getattr(backend, "name", backend.__class__.__name__)
            if time.time() - started >= self.timeout:
                attempts.append({
                    "backend": name,
                    "status": "skipped",
                    "error": f"Budget de {self.timeout:.0f} secondes dépassé.",
                    "elapsed_s": round(time.time() - started, 3),
                })
                break
            if hasattr(backend, "timeout"):
                backend.timeout = min(float(backend.timeout), backend_budget)
            backend_started = time.time()
            try:
                if progress_callback:
                    result = backend.generate(prompt, progress_callback=progress_callback)
                else:
                    result = backend.generate(prompt)
            except Exception as error:
                result = {"status": "error", "error": str(error)}
            attempt = {
                "backend": name,
                "status": result.get("status"),
                "error": result.get("error"),
                "elapsed_s": round(time.time() - backend_started, 3),
            }
            attempts.append(attempt)
            if time.time() - started >= self.timeout:
                attempt["status"] = "error"
                attempt["error"] = f"Délai maximal de {self.timeout:.0f} secondes atteint."
                break
            if result.get("status") == "ok" and valid_image_attachment(result.get("attachment")):
                result["backend"] = name
                result["attempts"] = attempts
                result["total_elapsed_s"] = round(time.time() - started, 3)
                return result
            if result.get("status") == "ok":
                attempt["status"] = "error"
                attempt["error"] = "Pièce jointe image invalide."
        timed_out = any(
            "Délai maximal" in str(attempt.get("error", "")) or "Budget" in str(attempt.get("error", ""))
            for attempt in attempts
        )
        status = "error" if timed_out else "skipped"
        error = (
            f"Délai maximal de {self.timeout:.0f} secondes atteint."
            if timed_out
            else "Aucun backend local d’image n’est joignable ou disponible. Vérifie ComfyUI sur 127.0.0.1:8188 et Automatic1111 sur 127.0.0.1:7860."
        )
        return {
            "status": status,
            "error": error,
            "attempts": attempts,
            "total_elapsed_s": round(time.time() - started, 3),
        }
