"""Validation et repli local pour les réécritures textuelles simples."""
import re


STOPWORDS = {
    "je", "tu", "il", "elle", "nous", "vous", "ils", "elles", "suis", "es", "est",
    "de", "du", "des", "le", "la", "les", "un", "une", "et", "a", "au", "aux",
    "ce", "cette", "te", "me", "se", "son", "sa", "ses", "pour", "par", "sur",
}
SYNONYMS = {
    "content": "ravi",
    "contente": "ravie",
    "heureux": "ravi",
    "heureuse": "ravie",
}
PARASITE_MARKERS = ["je suis harmonie", "je ne peux pas", "voici la correction", "reecris cette phrase"]


def normalize(text: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFD", str(text).casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def extract_source(question: str) -> str:
    if ":" not in question:
        return ""
    return question.rsplit(":", 1)[1].strip()


def comparison_text(text: str) -> str:
    return normalize(text).strip(" \t\r\n.!?…")


def contains_word(text: str, word: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.IGNORECASE) is not None


def response_is_valid(question: str, response: str) -> bool:
    source = extract_source(question)
    if not source or not response.strip():
        return False
    normalized_response = normalize(response)
    if any(marker in normalized_response for marker in PARASITE_MARKERS):
        return False
    if comparison_text(response) == comparison_text(source):
        return False
    source_words = [
        word
        for word in re.findall(r"\w+", normalize(source))
        if len(word) > 2 and word not in STOPWORDS
    ]
    if not source_words:
        return True
    return any(contains_word(normalized_response, word) for word in source_words)


def local_rewrite(question: str):
    source = extract_source(question)
    if not source:
        return None
    corrected = source
    changed = False
    if re.match(r"(?i)^bonjour\b", corrected):
        updated = re.sub(r"(?i)^bonjour\s*,?\s*", "Bonjour, ", corrected, count=1)
        changed = changed or updated != corrected
        corrected = updated
    updated = re.sub(r"(?i)\ballez\s+vous\b", "allez-vous", corrected)
    changed = changed or updated != corrected
    corrected = updated
    if "vocabulaire" in normalize(question):
        for simple, rich in SYNONYMS.items():
            updated = re.sub(r"(?i)(?<!\w)" + re.escape(simple) + r"(?!\w)", rich, corrected)
            changed = changed or updated != corrected
            corrected = updated
    if not changed:
        return None
    corrected = corrected[:1].upper() + corrected[1:]
    return corrected
