"""Demandes multimédias et validation des liens ouverts par l’interface."""
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, Optional


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
VIDEO_SUFFIXES = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
MEDIA_SUFFIXES = IMAGE_SUFFIXES | VIDEO_SUFFIXES | {".mp3", ".wav", ".ogg"}


def normalize_media_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def detect_media_request(question: str) -> Optional[str]:
    query = normalize_media_text(question)
    if re.search(r"\b(analyse|décris|decris|perçois|percois)\b.*\b(image|photo)\b", query) or re.search(
        r"\b(image|photo)\b.*\b(analyse|décris|decris)\b", query
    ):
        return "image_analyze"
    if "video" in query and re.search(r"\b(analyse|decris|percois|resume)\b", query):
        return "video_analyze"
    if "video" in query and re.search(r"\b(montage|monter|assemble|assembler|edite|editer|cree|creer)\b", query):
        return "video_montage"
    if "video" in query and re.search(r"\b(ouvre|ouvrir|lecture|lire|montre)\b", query):
        return "video_open"
    if re.search(r"\b(image|images|photo|photos)\b", query) and re.search(
        r"\b(genere|generer|generez|cree|creer|creez|invente|montre|recherche|cherche|internet|web)\b", query
    ):
        if "internet" in query or "web" in query or re.search(r"\b(recherche|cherche|montre)\b", query):
            return "image_search"
        return "image_generate"
    return None


def media_uri(attachment: Dict[str, Any]) -> str:
    """Retourne une URL HTTP ou un fichier local autorisé, jamais une scheme arbitraire."""
    url = attachment.get("url")
    if url:
        if not isinstance(url, str) or re.match(r"^https?://", url) is None:
            raise ValueError("URL multimédia non autorisée.")
        return url
    path = attachment.get("path")
    if not path:
        raise ValueError("Aucune ressource multimédia disponible.")
    local_path = Path(path).expanduser().resolve()
    if not local_path.is_file() or local_path.suffix.casefold() not in MEDIA_SUFFIXES:
        raise ValueError("Fichier multimédia local non autorisé.")
    return local_path.as_uri()


class MediaEngine:
    """Route les demandes multimédias vers des adaptations locales optionnelles."""

    def __init__(
        self,
        image_generator=None,
        web_search=None,
        vision_analyzer=None,
        reasoner=None,
        video_analyzer=None,
        video_editor=None,
    ):
        self.image_generator = image_generator
        self.web_search = web_search
        self.vision_analyzer = vision_analyzer
        self.reasoner = reasoner
        self.video_analyzer = video_analyzer
        self.video_editor = video_editor

    @staticmethod
    def _result(status: str, response: str, solver: str, attachments=None, **extra):
        return {
            "status": status,
            "response": response,
            "solver": solver,
            "attachments": attachments or [],
            "local": True,
            **extra,
        }

    def solve(self, question: str, context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        request = detect_media_request(question)
        if request is None:
            return None
        context = context or {}
        if request == "video_analyze":
            path = context.get("media_path") or context.get("video_path")
            if not path:
                return self._result(
                    "clarification",
                    "Quelle vidéo locale veux-tu que j’analyse ?",
                    "media_video_analysis",
                )
            if self.reasoner is not None:
                try:
                    return self.reasoner.analyze(path, question, context)
                except Exception as error:
                    return self._result("error", f"Analyse vidéo impossible : {error}", "multimodal_reasoner")
            if self.video_analyzer is None:
                return self._result(
                    "skipped",
                    "L’analyse vidéo locale n’est pas configurée : extracteur de frames ou modèle de vision requis.",
                    "media_video_analysis",
                )
            try:
                result = self.video_analyzer.analyze(str(path))
            except Exception as error:
                return self._result("error", f"Analyse vidéo impossible : {error}", "media_video_analysis")
            if result.get("status") != "ok":
                return self._result(
                    "skipped" if result.get("status") == "skipped" else "error",
                    result.get("error", "Analyse vidéo indisponible."),
                    "media_video_analysis",
                )
            return self._result("ok", result.get("response", ""), "media_video_analysis")
        if request == "video_montage":
            paths = context.get("media_paths") or context.get("media_path")
            if isinstance(paths, str):
                paths = [paths]
            if not paths:
                return self._result(
                    "clarification",
                    "Quelles vidéos locales veux-tu assembler ?",
                    "media_montage",
                )
            if self.video_editor is None:
                return self._result(
                    "skipped",
                    "Le mini-montage vidéo local n’est pas configuré : un éditeur local est requis.",
                    "media_montage",
                )
            try:
                result = self.video_editor.create_montage(paths, question, context.get("output_dir"))
            except Exception as error:
                return self._result("error", f"Montage vidéo impossible : {error}", "media_montage")
            if result.get("status") != "ok":
                return self._result(
                    "skipped" if result.get("status") == "skipped" else "error",
                    result.get("error", "Montage vidéo indisponible."),
                    "media_montage",
                )
            attachment = result.get("attachment")
            if not attachment:
                return self._result("error", "Le montage n’a retourné aucune vidéo.", "media_montage")
            try:
                media_uri(attachment)
            except ValueError as error:
                return self._result("error", str(error), "media_montage")
            return self._result(
                "ok",
                result.get("response", "Mini-montage vidéo créé localement."),
                "media_montage",
                [attachment],
                action="open_media",
            )
        if request == "video_open":
            path = context.get("media_path")
            if not path:
                return self._result(
                    "clarification",
                    "Quel fichier vidéo local veux-tu ouvrir ?",
                    "media_video",
                )
            return self._result(
                "ok",
                "Clique sur la miniature pour ouvrir la vidéo.",
                "media_video",
                [{"type": "video", "path": str(path)}],
                action="open_media",
            )
        if request == "image_analyze":
            path = context.get("image_path") or context.get("media_path")
            if not path:
                return self._result(
                    "clarification",
                    "Quelle image locale veux-tu que j’analyse ?",
                    "media_vision",
                )
            if self.reasoner is not None:
                try:
                    return self.reasoner.analyze(path, question, context)
                except Exception as error:
                    return self._result("error", f"Analyse multimodale impossible : {error}", "multimodal_reasoner")
            if self.vision_analyzer is None:
                return self._result(
                    "skipped",
                    "Le modèle local d’analyse d’images n’est pas configuré.",
                    "media_vision",
                )
            try:
                result = self.vision_analyzer.analyze(str(path))
            except Exception as error:
                return self._result("error", f"Analyse d image impossible : {error}", "media_vision")
            if result.get("status") != "ok":
                return self._result("skipped", result.get("error", "Modèle de vision indisponible."), "media_vision")
            return self._result("ok", result.get("response", ""), "media_vision")
        if request == "image_search":
            if self.web_search is None:
                return self._result(
                    "skipped",
                    "La recherche d’images sur Internet n’est pas configurée.",
                    "media_search",
                )
            try:
                attachment = self.web_search.search(question)
            except Exception as error:
                return self._result("error", f"Recherche d image impossible : {error}", "media_search")
            if not attachment:
                return self._result("skipped", "Aucune image Internet n’a été trouvée.", "media_search")
            return self._result(
                "ok",
                attachment.get("title") or "Voici une image trouvée sur Internet.",
                "media_search",
                [attachment],
            )
        if self.image_generator is None:
            return self._result(
                "skipped",
                "Le générateur local d’images n’est pas configuré.",
                "media_image",
            )
        try:
            progress_callback = context.get("progress_callback")
            if progress_callback:
                result = self.image_generator.generate(question, progress_callback=progress_callback)
            else:
                result = self.image_generator.generate(question)
        except Exception as error:
            return self._result("error", f"Génération d image impossible : {error}", "media_image")
        metadata = {
            key: result[key]
            for key in ("backend", "attempts", "total_elapsed_s")
            if key in result
        }
        if result.get("status") != "ok":
            status = "error" if result.get("status") == "error" else "skipped"
            return self._result(
                status,
                result.get("error", "Générateur d images indisponible."),
                "media_image",
                **metadata,
            )
        attachment = result.get("attachment")
        if not attachment:
            return self._result("error", "Le générateur n’a retourné aucune image.", "media_image", **metadata)
        return self._result(
            "ok",
            result.get("response", "Image générée localement."),
            "media_image",
            [attachment],
            **metadata,
        )
