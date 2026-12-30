"""Traductions locales pour les expressions courantes."""
from typing import Optional, Dict, Any


TRANSLATIONS = {
    ("bonjour", "japonais"): "konnichiwa",
    ("merci", "espagnol"): "gracias",
    ("chat", "arabe"): "قطة",
    ("bonjour", "anglais"): "hello",
    ("merci", "anglais"): "thank you",
    ("chat", "anglais"): "cat",
}


class TranslationEngine:
    """Répond localement aux traductions présentes dans le dictionnaire."""

    def solve(self, question: str) -> Optional[Dict[str, Any]]:
        query = question.lower()
        if "traduis" not in query and "comment dit-on" not in query:
            return None

        for (source, target), translation in TRANSLATIONS.items():
            if source in query and target in query:
                return {
                    "status": "ok",
                    "response": f"« {source} » en {target} : « {translation} ».",
                    "method": "dictionary",
                    "local": True,
                }
        return None


if __name__ == "__main__":
    engine = TranslationEngine()
    for question in [
        "Traduis 'bonjour' en japonais.",
        "Comment dit-on 'merci' en espagnol ?",
        "Traduis 'chat' en arabe.",
    ]:
        print(engine.solve(question))
