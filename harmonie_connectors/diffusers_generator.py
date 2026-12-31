"""Générateur Diffusers local avec chargement paresseux du modèle."""
import os
import uuid
from pathlib import Path
from typing import Optional


class DiffusersImageGenerator:
    name = "diffusers"

    def __init__(
        self,
        model_id: Optional[str] = None,
        output_dir: Optional[Path] = None,
        steps: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ):
        self.model_id = model_id or os.environ.get("HARMONIE_DIFFUSERS_MODEL", "runwayml/stable-diffusion-v1-5")
        self.output_dir = Path(output_dir) if output_dir is not None else Path(__file__).parent.parent / "data" / "generated_images"
        self.steps = steps or int(os.environ.get("HARMONIE_DIFFUSERS_STEPS", "16"))
        self.width = width or int(os.environ.get("HARMONIE_DIFFUSERS_WIDTH", "512"))
        self.height = height or int(os.environ.get("HARMONIE_DIFFUSERS_HEIGHT", "512"))
        self._pipeline = None

    def _load_pipeline(self):
        try:
            import torch
            from diffusers import StableDiffusionPipeline
        except ImportError:
            return None, "PyTorch et Diffusers ne sont pas installés."
        if self._pipeline is None:
            use_cuda = torch.cuda.is_available()
            dtype = torch.float16 if use_cuda else torch.float32
            local_files_only = os.environ.get("HARMONIE_DIFFUSERS_ALLOW_DOWNLOAD", "0") != "1"
            self._pipeline = StableDiffusionPipeline.from_pretrained(
                self.model_id,
                torch_dtype=dtype,
                local_files_only=local_files_only,
            )
            if use_cuda:
                self._pipeline = self._pipeline.to("cuda")
        return self._pipeline, None

    def generate(self, prompt: str, progress_callback=None) -> dict:
        if progress_callback:
            progress_callback({"type": "status", "data": {"backend": self.name}})
        try:
            pipeline, error = self._load_pipeline()
            if error:
                return {"status": "skipped", "error": error}
            result = pipeline(
                prompt=prompt,
                num_inference_steps=self.steps,
                guidance_scale=7.5,
                width=self.width,
                height=self.height,
            )
            if not result.images:
                return {"status": "error", "error": "Diffusers n’a retourné aucune image."}
            self.output_dir.mkdir(parents=True, exist_ok=True)
            path = self.output_dir / f"{uuid.uuid4().hex}.png"
            result.images[0].save(path)
            return {
                "status": "ok",
                "response": "Image générée localement avec Diffusers.",
                "attachment": {"type": "image", "path": str(path), "title": "Image générée localement"},
                "backend": self.name,
            }
        except Exception as error:
            return {"status": "error", "error": str(error)}
