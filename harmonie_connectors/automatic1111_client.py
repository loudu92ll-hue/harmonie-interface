"""Client local Automatic1111 pour la génération d’images."""
import base64
import os
import uuid
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx


class Automatic1111Client:
    name = "automatic1111"

    def __init__(
        self,
        base_url: Optional[str] = None,
        output_dir: Optional[Path] = None,
        timeout: float = 120.0,
        steps: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ):
        self.base_url = (base_url or os.environ.get("HARMONIE_A1111_URL", "http://127.0.0.1:7860")).rstrip("/")
        if urlparse(self.base_url).hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Automatic1111 doit rester accessible uniquement en loopback.")
        self.output_dir = Path(output_dir) if output_dir is not None else Path(__file__).parent.parent / "data" / "generated_images"
        self.timeout = timeout
        self.steps = steps or int(os.environ.get("HARMONIE_A1111_STEPS", "16"))
        self.width = width or int(os.environ.get("HARMONIE_A1111_WIDTH", "512"))
        self.height = height or int(os.environ.get("HARMONIE_A1111_HEIGHT", "512"))

    def generate(self, prompt: str, progress_callback=None) -> dict:
        if progress_callback:
            progress_callback({"type": "status", "data": {"backend": self.name}})
        try:
            response = httpx.post(
                f"{self.base_url}/sdapi/v1/txt2img",
                json={
                    "prompt": prompt,
                    "steps": self.steps,
                    "width": self.width,
                    "height": self.height,
                    "n_iter": 1,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            images = response.json().get("images", [])
            if not images:
                return {"status": "error", "error": "Automatic1111 n’a retourné aucune image."}
            encoded = images[0].split(",", 1)[-1]
            content = base64.b64decode(encoded)
            if not content or len(content) > 5 * 1024 * 1024:
                return {"status": "error", "error": "Image Automatic1111 invalide ou trop volumineuse."}
            self.output_dir.mkdir(parents=True, exist_ok=True)
            path = self.output_dir / f"{uuid.uuid4().hex}.png"
            path.write_bytes(content)
            return {
                "status": "ok",
                "response": "Image générée localement avec Automatic1111.",
                "attachment": {"type": "image", "path": str(path), "title": "Image générée localement"},
                "backend": self.name,
            }
        except Exception as error:
            return {"status": "error", "error": str(error)}
