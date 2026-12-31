"""
Harmonie - Moteur de raisonnement
Frameworks inspirés MIT/Oxford — prompts COURTS pour Ollama
"""

# === PROMPT SYSTÈME MINIMAL ===
SYSTEM_PROMPT = """Tu es Harmonie, assistante IA. Réponds clairement en français."""

# === FRAMEWORKS DE RAISONNEMENT (courts) ===
# Inspirés des méthodes MIT (pensée computationnelle) et Oxford (rigueur philosophique)

FRAMEWORKS = {
    # Pensée computationnelle (MIT)
    "math": " Raisonne étape par étape avec des notations mathématiques.",
    "logic": " Applique la logique formelle : prémisses → conclusion.",
    "tech": " Sois technique et précise.",

    # Rigueur philosophique (Oxford)
    "philo": " Analyse avec rigueur : définitions, arguments, nuances.",
    "ethics": " Considère les implications éthiques.",

    # Général
    "general": "",
    "creative": " Sois créative et originale.",
}

# Mots-clés pour détection de contexte
KEYWORDS = {
    "math": ["math", "calcul", "probabilité", "formule", "équation", "théorème", "algorithme"],
    "logic": ["logique", "démonstration", "prouver", "si... alors", "conséquence"],
    "tech": ["code", "python", "programme", "api", "docker", "algorithm", "technique"],
    "philo": ["conscience", "existence", "liberté", "sens", "réalité", "être", "néant"],
    "ethics": ["éthique", "moral", "juste", "bien", "mal", "responsable"],
    "creative": ["blague", "poème", "histoire", "invente", "crée", "imagine"],
}


class ReasoningEngine:
    """Moteur de raisonnement avec frameworks MIT/Oxford"""

    def __init__(self):
        pass

    def analyze_question(self, question: str) -> str:
        """Détermine le framework approprié"""
        q = question.lower()

        # Scorer chaque framework
        scores = {}
        for framework, keywords in KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in q)
            if score > 0:
                scores[framework] = score

        if not scores:
            return "general"

        # Retourner le framework avec le meilleur score
        return max(scores, key=scores.get)

    def get_system_prompt(self, user_query: str) -> str:
        """Retourne le prompt système complet (pour l'API /api/chat)"""
        framework = self.analyze_question(user_query)
        extra = FRAMEWORKS.get(framework, "")
        return f"{SYSTEM_PROMPT}{extra}"

    def get_enhanced_prompt(self, user_query: str) -> str:
        """
        Retourne un prompt COURT avec framework optionnel.
        CRITICAL: Ne PAS surcharger — Ollama répète sinon les instructions.
        """
        framework = self.analyze_question(user_query)
        extra = FRAMEWORKS.get(framework, "")

        # Prompt COURT : system + framework (si applicable) + question
        if extra:
            return f"{SYSTEM_PROMPT}{extra}\n\n{user_query}"
        return f"{SYSTEM_PROMPT}\n\n{user_query}"

    def get_self_improvement_prompt(self, previous_response: str, feedback: str = "") -> str:
        """
        Génère un prompt pour que l'IA s'auto-améliore.
        Utilisé quand l'utilisateur donne un feedback.
        """
        return f"""Tu es Harmonie. Voici ta réponse précédente :
"{previous_response[:200]}"

Améliore cette réponse en la rendant plus claire, précise et utile.
{feedback}"""


if __name__ == "__main__":
    engine = ReasoningEngine()

    test_questions = [
        "Quelle est la capitale de la France ?",
        "Explique la théorie de l'évolution",
        "Résous : 2x + 5 = 15",
        "Qu'est-ce que la conscience ?",
        "Génère du code Python",
        "Raconte-moi une blague",
    ]

    for q in test_questions:
        framework = engine.analyze_question(q)
        system = engine.get_system_prompt(q)
        print(f"\nQ: {q}")
        print(f"  Framework: {framework}")
        print(f"  System: {system[:80]}")
