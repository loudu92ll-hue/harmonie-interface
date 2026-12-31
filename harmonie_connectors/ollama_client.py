"""Client Ollama avec budgets de tokens, métriques et cache compressé."""
import json
import threading
import time
from typing import Optional, Dict, Any, Iterator

import httpx

from harmonie_core.compression import compress_text, decompress_text

OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:1b"
COMPLEX_MODEL = "qwen3.5:4b"
DEFAULT_TIMEOUT = 30.0
MAX_TOKENS = 128
TEMPERATURE = 0.7
SYSTEM_PROMPT = "Tu es Harmonie, assistante IA amicale. Réponds court et clair en français."
CACHE_MAX_ENTRIES = 32
CACHE_TTL = 60.0

_health_cache: Optional[Dict[str, Any]] = None
_health_cache_time: float = 0
_health_cache_ttl: float = 30.0
_client: Optional[httpx.Client] = None
_response_cache: Dict[tuple, bytes] = {}
_cache_lock = threading.Lock()
_cache_hits = 0
_cache_misses = 0


def _get_client() -> httpx.Client:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.Client(
            timeout=httpx.Timeout(DEFAULT_TIMEOUT, connect=5.0),
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
        )
    return _client


def healthcheck() -> Dict[str, Any]:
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


def _make_cache_key(model: str, prompt: str, system: str, token_limit: int, images: Optional[list] = None) -> tuple:
    return model, prompt, system, token_limit, tuple(images or ())


def _read_cache(key: tuple, start_time: float) -> Optional[Dict[str, Any]]:
    global _cache_hits
    with _cache_lock:
        payload = _response_cache.get(key)
    if payload is None:
        return None
    try:
        cached = json.loads(decompress_text(payload))
    except Exception:
        with _cache_lock:
            _response_cache.pop(key, None)
        return None
    cached_at = cached.pop("_cached_at", None)
    if cached_at is None or time.time() - cached_at > CACHE_TTL:
        with _cache_lock:
            _response_cache.pop(key, None)
        return None
    cached.update({
        "elapsed_s": round(time.time() - start_time, 4),
        "cache_hit": True,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "tokens_per_second": None,
    })
    with _cache_lock:
        _cache_hits += 1
    return cached


def _write_cache(key: tuple, result: Dict[str, Any]) -> None:
    cached_result = dict(result)
    cached_result["_cached_at"] = time.time()
    payload = compress_text(json.dumps(cached_result, ensure_ascii=False))
    with _cache_lock:
        if key not in _response_cache and len(_response_cache) >= CACHE_MAX_ENTRIES:
            _response_cache.pop(next(iter(_response_cache)))
        _response_cache[key] = payload


def cache_info() -> Dict[str, Any]:
    with _cache_lock:
        return {
            "entries": len(_response_cache),
            "hits": _cache_hits,
            "misses": _cache_misses,
            "compressed_bytes": sum(len(payload) for payload in _response_cache.values()),
            "ttl_s": CACHE_TTL,
        }


def clear_cache() -> None:
    global _cache_hits, _cache_misses
    with _cache_lock:
        _response_cache.clear()
        _cache_hits = 0
        _cache_misses = 0


def generate(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system: str = SYSTEM_PROMPT,
    max_tokens: Optional[int] = None,
    images: Optional[list] = None,
) -> Dict[str, Any]:
    """Génère une réponse avec un budget de tokens adapté et un cache compressé."""
    global _cache_misses
    start_time = time.time()
    token_limit = max_tokens if max_tokens is not None else MAX_TOKENS
    cache_key = _make_cache_key(model, prompt, system, token_limit, images)
    cached = _read_cache(cache_key, start_time)
    if cached is not None:
        return cached
    with _cache_lock:
        _cache_misses += 1

    try:
        client = _get_client()
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {
                "num_predict": token_limit,
                "temperature": TEMPERATURE,
                "top_p": 0.9,
                "top_k": 40,
            },
        }
        if images is not None:
            payload["images"] = images
        response = client.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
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
        result = {
            "status": "ok",
            "response": data.get("response", "").strip(),
            "elapsed_s": round(elapsed, 2),
            "model": model,
            "max_tokens": token_limit,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "tokens_per_second": tokens_per_second,
            "cache_hit": False,
        }
        try:
            _write_cache(cache_key, result)
        except Exception:
            pass
        return result
    except httpx.TimeoutException:
        return {"status": "error", "error": "Timeout", "elapsed_s": round(time.time() - start_time, 2)}
    except Exception as e:
        return {"status": "error", "error": str(e), "elapsed_s": round(time.time() - start_time, 2)}


def generate_stream(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system: str = SYSTEM_PROMPT,
    max_tokens: Optional[int] = None,
    images: Optional[list] = None,
) -> Iterator[Dict[str, Any]]:
    """Diffuse les fragments Ollama et retourne les métriques dans un événement final."""
    token_limit = max_tokens if max_tokens is not None else MAX_TOKENS
    start_time = time.time()
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": True,
        "options": {
            "num_predict": token_limit,
            "temperature": TEMPERATURE,
            "top_p": 0.9,
            "top_k": 40,
        },
    }
    if images is not None:
        payload["images"] = images
    try:
        with _get_client().stream(
            "POST",
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=DEFAULT_TIMEOUT,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if not data.get("done"):
                    yield {"type": "delta", "response": data.get("response", "")}
                    continue
                prompt_tokens = data.get("prompt_eval_count")
                completion_tokens = data.get("eval_count")
                total_tokens = None
                if prompt_tokens is not None or completion_tokens is not None:
                    total_tokens = (prompt_tokens or 0) + (completion_tokens or 0)
                tokens_per_second = None
                eval_duration = data.get("eval_duration")
                if completion_tokens and eval_duration:
                    tokens_per_second = round(completion_tokens * 1e9 / eval_duration, 2)
                yield {
                    "type": "done",
                    "result": {
                        "status": "ok",
                        "response": "",
                        "elapsed_s": round(time.time() - start_time, 2),
                        "model": model,
                        "max_tokens": token_limit,
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": total_tokens,
                        "tokens_per_second": tokens_per_second,
                        "cache_hit": False,
                    },
                }
    except httpx.TimeoutException:
        yield {"type": "error", "error": "Timeout", "elapsed_s": round(time.time() - start_time, 2)}
    except Exception as error:
        yield {"type": "error", "error": str(error), "elapsed_s": round(time.time() - start_time, 2)}


def generate_complex(
    prompt: str,
    system: str = SYSTEM_PROMPT,
    max_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    """Utilise le modèle 4B si disponible, avec repli sur le modèle rapide."""
    health = healthcheck()
    if health["status"] == "ok" and COMPLEX_MODEL not in health.get("model_list", []):
        fallback = generate(prompt, model=DEFAULT_MODEL, system=system, max_tokens=max_tokens)
        fallback["fallback_to_default"] = True
        return fallback

    result = generate(prompt, model=COMPLEX_MODEL, system=system, max_tokens=max_tokens)
    if result.get("status") == "error" and result.get("error") != "Timeout":
        fallback = generate(prompt, model=DEFAULT_MODEL, system=system, max_tokens=max_tokens)
        fallback["fallback_to_default"] = True
        return fallback
    return result


def close() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        _client.close()
        _client = None


if __name__ == "__main__":
    print("Test du client Ollama optimisé...")
    print(healthcheck())
    print(generate("Dis bonjour en français"))
    print(cache_info())
    close()
