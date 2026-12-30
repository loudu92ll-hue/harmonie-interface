"""Contexte partagé de type blackboard pour l’orchestrateur Harmonie."""
from typing import Optional, Dict, Any


class Blackboard:
    """Mémoire partagée simple pour l’intention, le contexte et l’incertitude."""

    def __init__(self, context: Optional[Dict[str, Any]] = None):
        self.values: Dict[str, Any] = dict(context or {})
        self.intent: Optional[str] = None
        self.uncertainty: float = 0.0
        self.trace: list = []

    def update(self, context: Optional[Dict[str, Any]] = None) -> None:
        if context:
            self.values.update(context)

    def begin_question(self, intent: str) -> None:
        self.intent = intent
        self.uncertainty = 0.0

    def set_intent(self, intent: str) -> None:
        self.intent = intent

    def set_uncertainty(self, value: float, reason: str) -> None:
        self.uncertainty = max(0.0, min(1.0, value))
        self.trace.append({"uncertainty": self.uncertainty, "reason": reason})

    def record(self, route: str) -> None:
        self.trace.append({"route": route, "intent": self.intent})

    def snapshot(self) -> Dict[str, Any]:
        return {
            "context": dict(self.values),
            "intent": self.intent,
            "uncertainty": self.uncertainty,
            "trace": list(self.trace),
        }
