"""Réponses déterministes pour les questions sur l’environnement Harmonie."""
from typing import Optional, Dict, Any


class EnvironmentEngine:
    """Utilise uniquement le contexte fourni, sans inventer d’information."""

    def solve(self, question: str, context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        context = context or {}
        query = question.lower()

        if "pays" in query:
            country = context.get("country")
            response = (
                f"Le contexte indique : {country}."
                if country
                else "Je ne sais pas : le pays n’est pas indiqué dans le contexte fourni."
            )
            return self._result(response, "country")

        if "outils" in query or "outil" in query:
            tools = context.get("tools") or []
            response = (
                "Mes outils disponibles sont : " + ", ".join(tools) + "."
                if tools
                else "Je ne sais pas : la liste des outils n’est pas fournie."
            )
            return self._result(response, "tools")

        if "ollama" in query or "connect" in query:
            response = (
                "Oui, je suis connectée à Ollama."
                if context.get("ollama")
                else "Ollama est indisponible pour le moment."
            )
            return self._result(response, "ollama")

        if "système" in query or "systeme" in query or " os" in query:
            os_name = context.get("os")
            response = (
                f"Le système indiqué dans le contexte est {os_name}."
                if os_name
                else "Je ne sais pas : le système n’est pas indiqué dans le contexte fourni."
            )
            return self._result(response, "os")

        return None

    @staticmethod
    def _result(response: str, method: str) -> Dict[str, Any]:
        return {
            "status": "ok",
            "response": response,
            "method": method,
            "local": True,
        }


if __name__ == "__main__":
    engine = EnvironmentEngine()
    context = {"os": "Windows", "ollama": True, "tools": ["maths", "code", "voix"]}
    for question in [
        "Dans quel pays te trouves-tu ?",
        "Quels outils as-tu à ta disposition ?",
        "Es-tu connectée à Ollama ?",
    ]:
        print(engine.solve(question, context))
