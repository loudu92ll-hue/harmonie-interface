"""Mémoire vectorielle locale légère, persistante et thread-safe."""
import hashlib
import json
import math
import re
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class LocalVectorMemory:
    """Utilise des empreintes lexicales normalisées, sans service ni modèle externe."""

    def __init__(self, path: Optional[Path] = None, dimension: int = 256):
        if dimension < 16:
            raise ValueError("La dimension vectorielle doit être d’au moins 16.")
        self.path = Path(path) if path is not None else Path(__file__).parent.parent / "data" / "vector_memory.json"
        self.dimension = dimension
        self._records: List[Dict[str, Any]] = []
        self._lock = threading.RLock()
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("dimension") != self.dimension or not isinstance(data.get("records"), list):
                raise ValueError("Format de mémoire vectorielle incompatible.")
            self._records = data["records"]
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
            raise ValueError(f"Mémoire vectorielle illisible : {error}") from error

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(
            json.dumps({"dimension": self.dimension, "records": self._records}, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(self.path)

    def _embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dimension
        tokens = re.findall(r"\w+", text.casefold(), flags=re.UNICODE)
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            vector[value % self.dimension] += 1.0 if (value >> 8) & 1 else -1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector

    @staticmethod
    def _public(record: Dict[str, Any], score: Optional[float] = None) -> Dict[str, Any]:
        result = {
            "id": record["id"],
            "text": record["text"],
            "metadata": dict(record.get("metadata", {})),
        }
        if score is not None:
            result["score"] = round(score, 6)
        return result

    def add(self, text: str, metadata: Optional[Dict[str, Any]] = None, record_id: Optional[str] = None) -> Dict[str, Any]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Le texte à mémoriser ne peut pas être vide.")
        record = {
            "id": record_id or uuid.uuid4().hex,
            "text": text,
            "metadata": dict(metadata or {}),
            "vector": self._embed(text),
        }
        with self._lock:
            self._records.append(record)
            self._save()
        return self._public(record)

    def search(self, query: str, limit: int = 5, threshold: float = 0.0) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        query_vector = self._embed(query)
        with self._lock:
            records = list(self._records)
        scored = []
        for record in records:
            vector = record["vector"]
            score = sum(left * right for left, right in zip(query_vector, vector))
            if score >= threshold:
                scored.append((score, record))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [self._public(record, score) for score, record in scored[:limit]]

    def __len__(self) -> int:
        with self._lock:
            return len(self._records)
