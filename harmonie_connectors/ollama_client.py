"""
Harmonie - Client Ollama optimisé pour la réactivité
Connexion persistante, paramètres optimisés, cache, support de l'historique
"""
import json
import time
import httpx
from typing import Optional, Dict, Any

# === CONFIGURATION OPTIMISÉE ===
OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:1b"  # Modèle rapide
DEFAULT_TIMEOUT = 30.0  # Timeout réduit
MAX_TOKENS = 128  # Limiter la longueur des réponses pour la vitesse
TEMPERATURE = 0.7

# Prompt système compact pour réduire le temps de traitement
SYSTEM_PROMPT = """Tu es Harmonie, assistante IA amicale. Réponds court et clair en français."""

# Cache
_health_cache: Optional[Dict[str, Any]] = None
_health_cache_time: float = 0
_health_cache_ttl: float = 30.0  # Cache healthcheck 30s

# Client HTTP persistant (reuse la connexion)
_client: Optional[httpx.Client] = None


def _get_client() -> httpx.Client:
    """Retourne le client HTTP persistant"""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.Client(
            timeout=httpx.Timeout(DEFAULT_TIMEOUT, connect=5.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
        )
    return _client


def healthcheck() -> Dict[str, Any]:
    """Vérifie la connexion Ollama avec cache"""
    global _health_cache, _health_cache_time

    now = time.time()
    if _health_cache is not None and (now - _health_cache_time) < _health_cache_ttl:
        return _health_cache

    try:
        client = _get_client()
        response = client.get(f"{OLLAMA_URL}/api/tags", timeout=5.0)
        response.raise_for_status()
        data = response.json()
        models = [m.get("name", "?") for m in data.get("models", [])]

        _health_cache = {"status": "ok", "models": len(models), "model_list": models}
        _health_cache_time = now
        return _health_cache
    except Exception as e:
        return {"status": "error", "error": str(e)}


def _options(num_predict: int = MAX_TOKENS, temperature: float = TEMPERATURE) -> dict:
    """Options de génération optimisées pour la vitesse"""
    return {
        "num_predict": num_predict,
        "temperature": temperature,
        "top_p": 0.9,
        "top_k": 40,
    }


def generate(prompt: str, model: str = DEFAULT_MODEL, system: str = SYSTEM_PROMPT) -> Dict[str, Any]:
    """Génère une réponse simple (sans mémoire) avec paramètres optimisés pour la vitesse"""
    start_time = time.time()

    try:
        client = _get_client()
        response = client.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": _options(),
            },
            timeout=DEFAULT_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        elapsed = time.time() - start_time
        return {
            "status": "ok",
            "response": data.get("response", "").strip(),
            "elapsed_s": round(elapsed, 2),
            "model": model,
        }
    except httpx.TimeoutException:
        return {"status": "error", "error": "Timeout", "elapsed_s": round(time.time() - start_time, 2)}
    except Exception as e:
        return {"status": "error", "error": str(e), "elapsed_s": round(time.time() - start_time, 2)}


def chat(messages, model: str = DEFAULT_MODEL, num_predict: int = MAX_TOKENS) -> Dict[str, Any]:
    """
    Génère une réponse AVEC mémoire de conversation (API /api/chat).

    messages : liste de dicts {"role": "system"|"user"|"assistant", "content": "..."}
    L'historique des échanges précédents permet au modèle de garder le contexte.
    """
    start_time = time.time()

    try:
        client = _get_client()
        response = client.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": False,
                "options": _options(num_predict=num_predict),
            },
            timeout=DEFAULT_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        content = (data.get("message") or {}).get("content", "").strip()
        elapsed = time.time() - start_time
        return {
            "status": "ok",
            "response": content,
            "elapsed_s": round(elapsed, 2),
            "model": model,
        }
    except httpx.TimeoutException:
        return {"status": "error", "error": "Timeout", "elapsed_s": round(time.time() - start_time, 2)}
    except Exception as e:
        return {"status": "error", "error": str(e), "elapsed_s": round(time.time() - start_time, 2)}


def close():
    """Ferme le client HTTP"""
    global _client
    if _client is not None and not _client.is_closed:
        _client.close()
        _client = None


if __name__ == "__main__":
    # Test rapide
    print("Test du client Ollama optimisé...")
    health = healthcheck()
    print(f"Health: {health}")

    result = generate("Dis bonjour en français")
    print(f"Résultat: {result}")

    # Test avec mémoire
    conversation = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "Je m'appelle Lotfi."},
        {"role": "assistant", "content": "Enchanté Lotfi !"},
        {"role": "user", "content": "Comment je m'appelle ?"},
    ]
    result = chat(conversation)
    print(f"Test mémoire: {result}")

    close()
