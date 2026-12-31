"""Connaissances factuelles locales pour les questions culturelles courantes."""
import unicodedata
from typing import Optional, Dict, Any


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


class KnowledgeEngine:
    """Répond aux faits simples sans dépendre du modèle de génération."""

    KNOWLEDGE = [
        (("capitale", "japon"), "La capitale du Japon est Tokyo."),
        (("capitale", "france"), "La capitale de la France est Paris."),
        (("miserables",), "Les Misérables est un roman de Victor Hugo, publié en 1862."),
        (("romeo", "juliette"), "Roméo et Juliette est une tragédie de William Shakespeare."),
        (("napoleon",), "Napoléon Bonaparte était un général et empereur français."),
    ]

    def solve(self, question: str) -> Optional[Dict[str, Any]]:
        normalized = normalize_text(question)
        for keywords, response in self.KNOWLEDGE:
            if all(keyword in normalized for keyword in keywords):
                return {
                    "status": "ok",
                    "response": response,
                    "method": "knowledge",
                    "local": True,
                }
        return None


if __name__ == "__main__":
    engine = KnowledgeEngine()
    for question in [
        "Qui a écrit Les Misérables ?",
        "Qui a écrit Roméo et Juliette ?",
        "Quelle est la capitale du Japon ?",
    ]:
        print(engine.solve(question))
