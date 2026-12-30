"""Notation des réponses pour le benchmark de fiabilité Harmonie."""
import unicodedata
from typing import Optional


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def evaluate_response(case: dict, response: str, status: str = "ok") -> Optional[bool]:
    """Retourne True/False, ou None pour une réponse manuelle en attente."""
    if case.get("manual") or status == "clarification":
        return None
    if status != "ok":
        return False

    text = normalize_text(response)
    for forbidden in case.get("forbidden", []):
        if normalize_text(forbidden) in text:
            return False
    if not all(normalize_text(required) in text for required in case.get("all_of", [])):
        return False
    alternatives = case.get("any_of", [])
    if alternatives and not any(normalize_text(alternative) in text for alternative in alternatives):
        return False
    return True
