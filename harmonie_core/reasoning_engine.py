"""
Harmonie - Moteur de raisonnement (version simplifiée)
Prompts courts pour éviter que Ollama répète les instructions
"""

# === PROMPTS COURTS ===

# Prompt système minimal — NE PAS inclure toutes les règles
SYSTEM_PROMPTMinimal = """Tu es Harmonie, assistante IA amicale et compétente.
Réponds de manière claire, concise et directe en français."""

# Frameworks sélectionnés dynamiquement (courts)
FRAMEWORKS = {
    "general": "",
    "math": " Utilise des notations mathématiques si pertinent.",
    "philo": " Réfléchis avec rigueur philosophique.",
    "tech": " Sois précise et technique.",
}


class ReasoningEngine:
    """Moteur de raisonnement simplifié — prompts courts"""
    
    def __init__(self):
        pass
    
    def analyze_question(self, question: str) -> str:
        """Détermine le contexte de la question (court)"""
        q = question.lower()
        if any(w in q for w in ["math", "probabilité", "calcul", "ensemble", "formule"]):
            return "math"
        elif any(w in q for w in ["conscience", "existence", "philosophie", "sens", "réalité"]):
            return "philo"
        elif any(w in q for w in ["code", "python", "programme", "technique", "comment"]):
            return "tech"
        return "general"
    
    def get_enhanced_prompt(self, user_query: str) -> str:
        """
        Retourne un prompt COURT pour Ollama.
        NE PAS inclure toutes les règles — juste la question + contexte minimal.
        """
        context = self.analyze_question(user_query)
        framework = FRAMEWORKS.get(context, "")
        
        # Prompt COURT : system + question seulement
        return f"{SYSTEM_PROMPTMinimal}{framework}\n\n{user_query}"


if __name__ == "__main__":
    engine = ReasoningEngine()
    for q in ["Quelle est la capitale de la France ?", "Explique la conscience", "Génère du code Python"]:
        print(f"\nQ: {q}")
        print(f"Prompt: {engine.get_enhanced_prompt(q)}")
