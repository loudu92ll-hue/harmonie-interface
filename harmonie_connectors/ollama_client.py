"""
Harmonie - Client Ollama optimisé pour la réactivité
Connexion persistante, paramètres optimisés, cache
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


def generate(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system: str = SYSTEM_PROMPT,
    max_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    """Génère une réponse avec un budget de tokens adapté."""
    start_time = time.time()
    token_limit = max_tokens if max_tokens is not None else MAX_TOKENS
    
    try:
        client = _get_client()
        response = client.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {
                    "num_predict": token_limit,
                    "temperature": TEMPERATURE,
                    "top_p": 0.9,
                    "top_k": 40,
                }
            },
            timeout=DEFAULT_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        
        elapsed = time.time() - start_time
        prompt_tokens = data.get("prompt_eval_count")
        completion_tokens = data.get("eval_count")
        total_tokens = None
        if prompt_tokens is not None or completion_tokens is not None:
            total_tokens = (prompt_tokens or 0) + (completion_tokens or 0)
        tokens_per_second = None
        eval_duration = data.get("eval_duration")
        if completion_tokens and eval_duration:
            tokens_per_second = round(completion_tokens * 1e9 / eval_duration, 2)
        return {
            "status": "ok",
            "response": data.get("response", "").strip(),
            "elapsed_s": round(elapsed, 2),
            "model": model,
            "max_tokens": token_limit,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "tokens_per_second": tokens_per_second,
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
    
    close()
