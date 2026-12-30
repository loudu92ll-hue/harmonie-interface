"""Résolution locale de syllogismes simples en français."""
import re
from typing import Optional, Dict, Any


def normalize_phrase(text: str) -> str:
    text = text.strip().lower().strip(" ?.!")
    text = re.sub(r"^(?:le|la|les|un|une|des|du|de la)\s+", "", text)
    if len(text) > 3 and text.endswith("s"):
        text = text[:-1]
    return text


class LogicEngine:
    """Valide les syllogismes de la forme « tous les A sont B… »."""

    PATTERN = re.compile(
        r"si tous (?:le |la |les )?(?P<type1>.+?) sont (?:des |le |la |les )?"
        r"(?P<class1>.+?) et (?P<name>.+?) est (?:un |une |le |la )?"
        r"(?P<type2>.+?), (?P=name) est-il (?:un |une |le |la )?(?P<class2>.+)",
        re.IGNORECASE,
    )

    def solve(self, question: str) -> Optional[Dict[str, Any]]:
        match = self.PATTERN.search(question.strip())
        if not match:
            return None

        type1 = normalize_phrase(match.group("type1"))
        class1 = normalize_phrase(match.group("class1"))
        type2 = normalize_phrase(match.group("type2"))
        class2 = normalize_phrase(match.group("class2"))
        name = match.group("name").strip()
        conclusion = match.group("class2").strip(" ?.!")

        if type1 != type2 or class1 != class2:
            return None

        response = f"Oui, {name} appartient à la catégorie « {conclusion} ». Les prémisses sont valides."
        return {
            "status": "ok",
            "response": response,
            "method": "syllogism",
            "valid": True,
            "local": True,
        }


if __name__ == "__main__":
    engine = LogicEngine()
    for question in [
        "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?",
        "Si tous les humains sont mortels et Socrate est humain, Socrate est-il mortel ?",
    ]:
        print(engine.solve(question))
