"""Client local ComfyUI pour la génération d’images, limité à loopback."""
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx


class ComfyUIClient:
    name = "comfyui"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8188",
        checkpoint: Optional[str] = None,
        output_dir: Optional[Path] = None,
        timeout: float = 120.0,
        steps: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ):
        if urlparse(base_url).hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("ComfyUI doit rester accessible uniquement en loopback.")
        self.base_url = base_url.rstrip("/")
        checkpoint = checkpoint or os.environ.get("HARMONIE_COMFY_CHECKPOINT")
        self.checkpoint = re.split(r"[\\/]", str(checkpoint))[-1] if checkpoint else None
        self.output_dir = Path(output_dir) if output_dir is not None else Path(__file__).parent.parent / "data" / "generated_images"
        self.timeout = timeout
        self.steps = steps or int(os.environ.get("HARMONIE_COMFY_STEPS", "16"))
        self.width = width or int(os.environ.get("HARMONIE_COMFY_WIDTH", "512"))
        self.height = height or int(os.environ.get("HARMONIE_COMFY_HEIGHT", "512"))

    def _workflow(self, prompt: str) -> dict:
        return {
            "3": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": self.checkpoint}},
            "4": {"class_type": "EmptyLatentImage", "inputs": {"width": self.width, "height": self.height, "batch_size": 1}},
            "5": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": uuid.uuid4().int % (2**32),
                    "steps": self.steps,
                    "cfg": 7.0,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                    "model": ["3", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["4", 0],
                },
            },
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["3", 1]}},
            "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "low quality, blurry", "clip": ["3", 1]}},
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["3", 2]}},
            "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "Harmonie", "images": ["8", 0]}},
        }

    def generate(self, prompt: str, progress_callback=None) -> dict:
        if not self.checkpoint:
            return {"status": "skipped", "error": "Définis HARMONIE_COMFY_CHECKPOINT avec un checkpoint local."}
        stop_event = threading.Event()
        watcher = None
        try:
            client_id = uuid.uuid4().hex
            response = httpx.post(
                f"{self.base_url}/prompt",
                json={"prompt": self._workflow(prompt), "client_id": client_id},
                timeout=10.0,
            )
            response.raise_for_status()
            prompt_id = response.json()["prompt_id"]
            if progress_callback:
                watcher = threading.Thread(
                    target=self._watch_progress,
                    args=(client_id, progress_callback, stop_event),
                    daemon=True,
                )
                watcher.start()
            deadline = time.time() + self.timeout
            while time.time() < deadline:
                history = httpx.get(f"{self.base_url}/history/{prompt_id}", timeout=10.0)
                history.raise_for_status()
                entry = history.json().get(prompt_id)
                if entry:
                    attachment = self._save_output(entry.get("outputs", {}), prompt_id)
                    if attachment:
                        return {
                            "status": "ok",
                            "response": "Image générée localement avec ComfyUI.",
                            "attachment": attachment,
                        }
                time.sleep(0.5)
            return {"status": "error", "error": "Délai de génération ComfyUI dépassé."}
        except Exception as error:
            return {"status": "error", "error": str(error)}
        finally:
            stop_event.set()
            if watcher is not None:
                watcher.join(timeout=1.0)

    def _watch_progress(self, client_id: str, callback, stop_event: threading.Event) -> None:
        try:
            from websockets.sync.client import connect
        except ImportError:
            return
        uri = self.base_url.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
        try:
            with connect(f"{uri}/ws?clientId={client_id}", open_timeout=5.0) as websocket:
                while not stop_event.is_set():
                    try:
                        message = websocket.recv(timeout=1.0)
                    except TimeoutError:
                        continue
                    except Exception:
                        break
                    if isinstance(message, bytes):
                        continue
                    try:
                        data = json.loads(message)
                        if data.get("type") in {"progress", "executing", "status"}:
                            callback(data)
                    except Exception:
                        continue
        except Exception:
            return

    def _save_output(self, outputs: dict, prompt_id: str) -> Optional[dict]:
        for output in outputs.values():
            for image in output.get("images", []):
                filename = Path(image.get("filename", "")).name
                if not filename or Path(filename).suffix.casefold() not in {".png", ".jpg", ".jpeg", ".webp"}:
                    continue
                response = httpx.get(f"{self.base_url}/view", params=image, timeout=30.0)
                response.raise_for_status()
                self.output_dir.mkdir(parents=True, exist_ok=True)
                safe_prompt_id = re.sub(r"[^A-Za-z0-9_-]", "_", prompt_id)
                path = self.output_dir / f"{safe_prompt_id}_{filename}"
                path.write_bytes(response.content)
                return {"type": "image", "path": str(path), "title": "Image générée localement"}
        return None
