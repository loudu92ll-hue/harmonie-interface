"""
Harmonie - Générateur de code
Utilise Ollama pour générer du code Python à la demande
"""
import re
from harmonie_connectors.ollama_client import generate, generate_complex
from harmonie_core.code_guard import validate_python_code

# === DÉTECTION DE DEMANDE DE CODE ===

CODE_TRIGGERS = [
    "genère du code",
    "écris du code",
    "crée un script",
    "programme",
    "code python",
    "script python",
    "fonction python",
    "classe python",
    "écris une fonction",
    "crée une fonction",
    "développe une fonction",
    "code source",
    "réécris du code",
    "réécris ce code",
    "réécris le code",
    "réécrire du code",
    "refactorise",
    "améliore ce code",
    "optimise ce code",
]

REWRITE_CODE_TRIGGERS = ["réécris", "réécrire", "refactorise", "améliore", "optimise"]


def is_code_request(text: str) -> bool:
    """Détecte si la requête demande du code"""
    text_lower = text.lower()
    return any(trigger in text_lower for trigger in CODE_TRIGGERS)


def is_code_rewrite_request(text: str) -> bool:
    text_lower = text.lower()
    return any(trigger in text_lower for trigger in REWRITE_CODE_TRIGGERS)


def extract_code_spec(text: str) -> str:
    """Extrait la specification du code à générer"""
    spec = text
    for trigger in CODE_TRIGGERS:
        spec = re.sub(re.escape(trigger), "", spec, flags=re.IGNORECASE)
    return spec.strip(" :-?,")

# === PROMPTS DE GÉNÉRATION DE CODE ===

CODE_SYSTEM_PROMPT = "Tu es un expert Python. Fournis uniquement le code demandé, sans exemple, commentaire ou explication."
CODE_REWRITE_MAX_TOKENS = 256


def generate_code(spec: str) -> dict:
    """
    Génère du code Python à partir d'une specification.
    Retourne un dict avec le code et des métadonnées.
    """
    rewrite = is_code_rewrite_request(spec)
    action = (
        "Réécris et corrige le code Python fourni en conservant le comportement attendu"
        if rewrite
        else "Génère du code Python pour"
    )
    prompt = f"{action} : {spec}\n\nCode Python :"

    try:
        if rewrite:
            result = generate(prompt, system=CODE_SYSTEM_PROMPT, max_tokens=CODE_REWRITE_MAX_TOKENS)
        else:
            result = generate_complex(prompt, system=CODE_SYSTEM_PROMPT, max_tokens=512)
        if result["status"] == "ok":
            code = result["response"]
            code_block = extract_code_block(code)
            code = code_block or code
            validation = validate_python_code(code)
            if not validation["valid"]:
                return {
                    "status": "error",
                    "error": validation["error"],
                    "code": code,
                    "raw_response": code,
                }
            return {
                "status": "ok",
                "code": code,
                "raw_response": code,
                "elapsed_s": result.get("elapsed_s", 0),
                "max_tokens": result.get("max_tokens"),
                "prompt_tokens": result.get("prompt_tokens"),
                "completion_tokens": result.get("completion_tokens"),
                "total_tokens": result.get("total_tokens"),
                "tokens_per_second": result.get("tokens_per_second"),
                "validation": validation,
            }
        else:
            return {
                "status": "error",
                "error": result.get("error", "Erreur inconnue"),
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


def extract_code_block(text: str) -> str:
    """Extrait le bloc de code d'une réponse (entre ```python et ```)"""
    # Pattern pour les blocs de code Markdown
    pattern = r'```python\n(.*?)```'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Pattern alternatif sans langage
    pattern2 = r'```\n(.*?)```'
    match2 = re.search(pattern2, text, re.DOTALL)
    if match2:
        return match2.group(1).strip()
    
    return None


def save_code_to_file(code: str, filename: str = "generated_code.py") -> str:
    """Valide puis sauvegarde le code généré dans un fichier."""
    validation = validate_python_code(code)
    if not validation["valid"]:
        raise ValueError(validation["error"])
    from pathlib import Path

    data_dir = Path(__file__).parent.parent / "data" / "generated_code"
    data_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = data_dir / filename
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(code)
    
    return str(file_path)


# === TEST ===

if __name__ == "__main__":
    # Test de détection
    test_queries = [
        "Génère du code Python pour additionner deux nombres",
        "Crée un script qui affiche bonjour",
        "Écris une fonction pour calculer la factorielle",
        "Quelle est la météo ?",  # Ne devrait pas détecter
    ]
    
    for q in test_queries:
        print(f"'{q}' → code_request: {is_code_request(q)}")
    
    # Test de génération (nécessite Ollama)
    print("\nTest génération code...")
    result = generate_code("une fonction qui additionne deux nombres")
    print(f"Statut: {result['status']}")
    if result["status"] == "ok":
        print(f"Code:\n{result['code'][:200]}...")
