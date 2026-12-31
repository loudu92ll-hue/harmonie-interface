"""
Harmonie - Moteur de raisonnement
Frameworks courts pour les mathématiques, la logique et la philosophie de l’IA.
"""
import re

SYSTEM_PROMPT = "Tu es Harmonie. Réponds en français, directement, sans inventer."

FRAMEWORKS = {
    "math": " Maths : résultat → formule → vérification. Notations : f(x), lim, ∑, ∂f/∂x, P(A|B)=P(A∩B)/P(B).",
    "logic": " Logique : prémisses → conclusion ; vérifie la validité.",
    "tech": " Technique : définition précise et concise ; utilise les termes exacts.",
    "science": " Science : mécanisme ou définition exact, court et vérifiable ; si incertain, dis je ne sais pas.",
    "philo": " Philosophie : définition → argument → limite ; réponds avec nuance et sans inventer.",
    "ethics": " Éthique : principe → conséquence → décision.",
    "env": " Environnement : utilise uniquement le contexte réel ; si absent, dis je ne sais pas.",
    "creative": " Crée brièvement et complètement, produis uniquement le contenu demandé sans introduction ni dialogue ; blague : question + réponse amusante, sans violence ; poème : court et cohérent.",
    "general": "",
}

KEYWORDS = {
    "math": [
        "math", "calcul", "calcule", "calculer", "probabilité", "formule", "équation", "théorème",
        "algorithme", "résolue", "combien", "secondes", "minutes", "heures",
    ],
    "logic": [
        "logique", "démonstration", "prouver", "conséquence", "si tous",
        "prochain nombre", "séquence", "mammifère",
    ],
    "science": [
        "ciel", "bleu", "gravitation", "gravité", "évolution", "darwin", "atome",
        "planète", "physique", "chimie", "biologie", "espèces", "especes",
    ],
    "tech": ["code", "python", "programme", "api", "docker", "algorithm", "technique"],
    "philo": [
        "conscience", "existence", "liberté", "sens", "réalité", "être", "néant",
        "intelligence artificielle", "ia",
    ],
    "ethics": ["éthique", "moral", "juste", "responsable"],
    "env": [
        "pays", "outils", "ollama", "fichiers", "connectée", "connecte",
        "connexion", "machine", "système", "systeme", "os",
    ],
    "creative": ["blague", "poème", "histoire", "invente", "crée", "imagine"],
}

TOKEN_BUDGETS = {
    "general": 96,
    "logic": 128,
    "math": 160,
    "science": 256,
    "philo": 256,
    "ethics": 192,
    "env": 128,
    "tech": 256,
    "creative": 192,
}

COMPLEX_FRAMEWORKS = {"tech", "science", "philo", "ethics"}
COMPLEX_QUESTION_MIN_LENGTH = 80
SHORT_COMPLEX_TOKEN_BUDGET = 128
REWRITE_KEYWORDS = ["réécris", "réécrire", "réécriture", "reformule", "reformulation", "corrige", "améliore"]
REWRITE_SYSTEM_PROMPT = "Tu réécris des textes en français. Réponds uniquement avec le texte final, sans ton nom, sans introduction et sans explication."
REWRITE_INSTRUCTION = " Réécris seulement le texte après « : », en conservant tous ses éléments et en corrigeant la grammaire. Réponse : texte corrigé uniquement, sans introduction, sans explication."
VOCABULARY_INSTRUCTION = " Utilise obligatoirement un synonyme plus précis ou plus soutenu que les mots simples du texte source. Exemple : « je suis content » → « je suis ravi »."


class ReasoningEngine:
    """Sélectionne un cadre de raisonnement et un budget de tokens."""

    def __init__(self):
        self.system_prompt = SYSTEM_PROMPT
        self.rewrite_system_prompt = REWRITE_SYSTEM_PROMPT

    @staticmethod
    def _contains_keyword(text: str, keyword: str) -> bool:
        pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
        return re.search(pattern, text, re.IGNORECASE) is not None

    def analyze_question(self, question: str) -> str:
        q = question.lower()
        scores = {}
        for framework, keywords in KEYWORDS.items():
            score = sum(1 for keyword in keywords if self._contains_keyword(q, keyword))
            if score:
                scores[framework] = score
        if not scores:
            return "general"
        return max(scores, key=scores.get)

    def get_token_budget(self, question: str) -> int:
        framework = self.analyze_question(question)
        budget = TOKEN_BUDGETS.get(framework, 96)
        if framework == "general" and len(question) < 60:
            return 64
        if framework in COMPLEX_FRAMEWORKS and len(question) < COMPLEX_QUESTION_MIN_LENGTH:
            return min(budget, SHORT_COMPLEX_TOKEN_BUDGET)
        if len(question) > 240:
            budget = min(budget + 32, 256)
        return budget

    def requires_complex_model(self, question: str) -> bool:
        return (
            self.analyze_question(question) in COMPLEX_FRAMEWORKS
            and len(question) >= COMPLEX_QUESTION_MIN_LENGTH
        )

    def is_rewrite_request(self, question: str) -> bool:
        return any(self._contains_keyword(question, keyword) for keyword in REWRITE_KEYWORDS)

    def get_enhanced_prompt(
        self,
        user_query: str,
        environment: str = "",
        previous_response: str = "",
        memory_context: str = "",
        writing_mode: str = "",
    ) -> str:
        """Retourne le cadre, le contexte réel optionnel et la question."""
        framework = self.analyze_question(user_query)
        extra = FRAMEWORKS.get(framework, "")
        context = f"Contexte réel : {environment}." if framework == "env" and environment else ""
        rewrite = self.is_rewrite_request(user_query)
        rewrite_instruction = REWRITE_INSTRUCTION if rewrite else ""
        previous = f" Réponse précédente : {previous_response.rstrip().rstrip('.')}." if rewrite and previous_response else ""
        vocabulary = VOCABULARY_INSTRUCTION if rewrite and re.search(r"\bvocabulaire\b", user_query, re.IGNORECASE) else ""
        mode = f" Mode d’écriture demandé : {writing_mode}." if rewrite and writing_mode else ""
        memory = f" Références de style et de vocabulaire : {memory_context}" if rewrite and memory_context else ""
        table = ""
        if re.search(r"\b(tableau|table)\b", user_query, re.IGNORECASE):
            table = " Tableau Markdown : en-têtes non vides, séparateur valide et nombre de colonnes constant."
        instructions = " ".join(part.strip() for part in (extra, context, previous, rewrite_instruction, vocabulary, mode, memory, table) if part)
        if instructions:
            return f"{instructions}\n\n{user_query}"
        return user_query

    def get_self_improvement_prompt(self, previous_response: str, feedback: str = "") -> str:
        return f"Améliore cette réponse en français, sans inventer : {previous_response[:160]}\n{feedback}"


if __name__ == "__main__":
    engine = ReasoningEngine()
    test_questions = [
        "Quelle est la capitale de la France ?",
        "Explique la théorie de l'évolution",
        "Résolue : 2x + 5 = 15",
        "Qu'est-ce que la conscience ?",
        "Génère du code Python",
        "Raconte-moi une blague",
    ]
    for question in test_questions:
        framework = engine.analyze_question(question)
        print(f"\nQ: {question}")
        print(f"  Framework: {framework} | tokens: {engine.get_token_budget(question)}")
        print(f"  Prompt: {engine.get_enhanced_prompt(question)}")
