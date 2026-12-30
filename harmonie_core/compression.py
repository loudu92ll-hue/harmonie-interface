"""Compression et décompression sans perte pour les données texte locales."""
import zlib
from typing import Dict


def compress_text(text: str) -> bytes:
    """Compresse une chaîne UTF-8 en bytes zlib."""
    if not isinstance(text, str):
        raise TypeError("text doit être une chaîne")
    return zlib.compress(text.encode("utf-8"), level=6)


def decompress_text(payload: bytes) -> str:
    """Restitue exactement la chaîne compressée."""
    if not isinstance(payload, bytes):
        raise TypeError("payload doit être des bytes")
    return zlib.decompress(payload).decode("utf-8")


def compression_stats(text: str, payload: bytes) -> Dict[str, float]:
    """Retourne les tailles originale et compressée, ainsi que leur ratio."""
    original_size = len(text.encode("utf-8"))
    compressed_size = len(payload)
    ratio = compressed_size / original_size if original_size else 0.0
    return {
        "original_bytes": original_size,
        "compressed_bytes": compressed_size,
        "ratio": round(ratio, 3),
    }


if __name__ == "__main__":
    original = "Harmonie " * 100
    compressed = compress_text(original)
    assert decompress_text(compressed) == original
    print(compression_stats(original, compressed))
