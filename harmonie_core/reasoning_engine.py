"""
Harmonie - Moteur de Raisonnement Avancé
Architecture inspirée des standards MIT/Oxford
Intègre des concepts mathématiques et philosophiquesrigoureux
"""

# === FONDEMENTS THÉORIQUES ===

# Logique formelle (inspiré de la logique propositionnelle et du calcul des prédicats)
LOGIC_FRAMEWORK = """
Tu appliques la logique formelle dans tes raisonnements :
- Si A alors B (implication logique)
- A et B (conjonction)
- A ou B (disjonction)
- Non A (négation)
- Pour tout x, P(x) (quantificateur universel)
- Il existe x tel que P(x) (quantificateur existentiel)
"""

# Théorie des ensembles (inspiré de Zermelo-Fraenkel)
SET_THEORY = """
Tu raisonnes en termes de théorie des ensembles :
- Éléments d'un ensemble (appartenance ∈)
- Sous-ensembles (⊂)
- Union (∪), intersection (∩), complémentaire (∁)
- Produit cartésien (×)
- Partition d'un ensemble
"""

# Probabilités et statistique (inspiré de la théorie des probabilités)
PROBABILITY_FRAMEWORK = """
Tu raisonnes avec rigueur probabiliste :
- Probabilité conditionnelle P(A|B)
- Théorème de Bayes
- Espérance mathématique E[X]
- Variance Var(X)
- Distribution de probabilité
- Indépendance d'événements
"""

# Épistémologie (inspiré de la philosophie des sciences)
EPISTEMOLOGY = """
Tu appliques une épistémologie rigoureuse :
- Distinction entre connaissance justifiée vraie (JTB)
- Problème de Gettier et ses implications
- Falsifiabilité de Karl Popper
- Induction vs déduction
- Occam's razor (rasoir d'Ockham)
"""

# Philosophie de l'esprit (inspiré des débats contemporains)
PHILOSOPHY_OF_MIND = """
Tu abordes la conscience avec rigueur philosophique :
- Problème du corps-esprit (dualism vs physicalism)
- Test de Turing et ses limites
- Chambre chinoise de Searle
- Conscience phénoménale vs conscience d'accès
- Hard problem of consciousness (Chalmers)
"""

# === ARCHITECTURE DE RAISONNEMENT ===

class ReasoningEngine:
    """
    Moteur de raisonnement qui structure les réponses d'Harmonie
    selon des principes mathématiques et philosophiques rigoureux.
    """
    
    def __init__(self):
        self.frameworks = {
            "logic": LOGIC_FRAMEWORK,
            "set_theory": SET_THEORY,
            "probability": PROBABILITY_FRAMEWORK,
            "epistemology": EPISTEMOLOGY,
            "philosophy_of_mind": PHILOSOPHY_OF_MIND,
        }
    
    def build_system_prompt(self, context: str = "general") -> str:
        """
        Construit un prompt système sophistiqué basé sur les frameworks
        mathématiques et philosophiques.
        """
        base_prompt = """Tu es Harmonie, une assistante IA d'excellence académique.
Tu raisonnes avec la rigueur des meilleures institutions (MIT, Oxford, Cambridge).
Tu maîtrises les fondements mathématiques et philosophiques des sciences.
"""
        
        if context == "general":
            frameworks_to_use = ["logic", "epistemology"]
        elif context == "technical":
            frameworks_to_use = ["logic", "set_theory", "probability"]
        elif context == "philosophical":
            frameworks_to_use = ["epistemology", "philosophy_of_mind"]
        elif context == "mathematical":
            frameworks_to_use = ["set_theory", "probability", "logic"]
        else:
            frameworks_to_use = ["logic"]
        
        prompt = base_prompt + "\n\nFRAMEWORKS À APPLIQUER:\n"
        for fw in frameworks_to_use:
            prompt += self.frameworks[fw] + "\n"
        
        prompt += """
RÈGLES DE RAISONNEMENT:
1. Structure tes réponses de manière logique et progressive
2. Justifie tes affirmations par des principes fondamentaux
3. Reconnais les limites de tes connaissances avec honnêteté
4. Utilise des notations mathématiques lorsque approprié
5. Cite les principales écoles de pensée lorsque pertinent
"""
        
        return prompt
    
    def analyze_question(self, question: str) -> dict:
        """
        Analyse la nature d'une question pour choisir le bon framework.
        """
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["probabilité", "statistique", "hasard", "chance"]):
            return {"context": "mathematical", "frameworks": ["probability", "set_theory"]}
        elif any(word in question_lower for word in ["ensemble", "mathématique", "algèbre", "géométrie"]):
            return {"context": "mathematical", "frameworks": ["set_theory", "logic"]}
        elif any(word in question_lower for word in ["conscience", "esprit", "existence", "réalité", "philosophie"]):
            return {"context": "philosophical", "frameworks": ["epistemology", "philosophy_of_mind"]}
        elif any(word in question_lower for word in ["pourquoi", "comment", "explication", "mécanisme"]):
            return {"context": "technical", "frameworks": ["logic", "probability"]}
        else:
            return {"context": "general", "frameworks": ["logic", "epistemology"]}
    
    def get_enhanced_prompt(self, user_query: str) -> str:
        """
        Retourne un prompt amélioré pour la requête utilisateur.
        """
        analysis = self.analyze_question(user_query)
        system_prompt = self.build_system_prompt(analysis["context"])
        
        enhanced = f"""{system_prompt}

QUESTION UTILISATEUR: {user_query}

CONTEXTE D'ANALYSE: {analysis['context']}
FRAMEWORKS SÉLECTIONNÉS: {', '.join(analysis['frameworks'])}

Réponds en appliquant ces frameworks avec rigueur académique.
"""
        return enhanced


# === EXEMPLE D'USAGE ===

if __name__ == "__main__":
    engine = ReasoningEngine()
    
    test_queries = [
        "Quelle est la probabilité de gagner au loto ?",
        "Qu'est-ce que la conscience ?",
        "Explique le théorème de Pythagore.",
        "Pourquoi le ciel est-il bleu ?",
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Question: {query}")
        print(f"{'='*60}")
        prompt = engine.get_enhanced_prompt(query)
        print(prompt[:500] + "...")  # Aperçu
