"""Schémas et conversion Markdown pour les réponses structurées Harmonie."""
import re
from typing import Any, Dict, List


RESPONSE_STATUSES = {"ok", "error", "skipped", "clarification"}
MEDIA_TYPES = {"image", "video", "audio", "file"}


def _valid_media(media: Any) -> bool:
    if not isinstance(media, dict) or media.get("type") not in MEDIA_TYPES:
        return False
    for key in ("url", "path"):
        value = media.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            return False
    url = media.get("url")
    if url is not None and re.match(r"^https?://", url) is None:
        return False
    for key in ("width", "height"):
        value = media.get(key)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value <= 0):
            return False
    return True


def validate_response_payload(payload: Any) -> Dict[str, Any]:
    """Valide les champs obligatoires et les pièces jointes sans rejeter les métadonnées."""
    if not isinstance(payload, dict):
        return {"valid": False, "errors": ["La réponse doit être un objet."]}
    errors = []
    status = payload.get("status")
    if status not in RESPONSE_STATUSES:
        errors.append("Statut de réponse invalide.")
    if not isinstance(payload.get("response"), str):
        errors.append("La réponse texte doit être une chaîne.")
    if "solver" in payload and not isinstance(payload["solver"], str):
        errors.append("Le solver doit être une chaîne.")
    attachments = payload.get("attachments", [])
    if not isinstance(attachments, list) or any(not _valid_media(item) for item in attachments):
        errors.append("Une pièce jointe est invalide.")
    return {"valid": not errors, "errors": errors}


def _table_cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_table_separator(line: str) -> bool:
    cells = _table_cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def parse_markdown(text: str) -> List[Dict[str, Any]]:
    """Convertit les titres, listes, blocs de code et tableaux Markdown en blocs."""
    lines = text.splitlines()
    blocks = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        fence = re.match(r"^```(\w*)\s*$", line)
        if fence:
            index += 1
            code_lines = []
            while index < len(lines) and not lines[index].startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += index < len(lines)
            blocks.append({"type": "code", "language": fence.group(1), "text": "\n".join(code_lines)})
            continue
        if index + 1 < len(lines) and line.lstrip().startswith("|") and _is_table_separator(lines[index + 1]):
            headers = _table_cells(line)
            index += 2
            rows = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                rows.append(_table_cells(lines[index]))
                index += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            blocks.append({"type": "heading", "level": len(heading.group(1)), "text": heading.group(2)})
            index += 1
            continue
        if re.match(r"^\s*[-*]\s+", line):
            items = []
            while index < len(lines) and re.match(r"^\s*[-*]\s+", lines[index]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[index]))
                index += 1
            blocks.append({"type": "list", "items": items})
            continue
        paragraph = [line.strip()]
        index += 1
        while index < len(lines) and lines[index].strip():
            if lines[index].lstrip().startswith("|") or re.match(r"^```|^#{1,6}\s+|^\s*[-*]\s+", lines[index]):
                break
            paragraph.append(lines[index].strip())
            index += 1
        blocks.append({"type": "paragraph", "text": " ".join(paragraph)})
    return blocks


def validate_markdown_tables(text: str) -> Dict[str, Any]:
    tables = [block for block in parse_markdown(text) if block["type"] == "table"]
    errors = []
    if not tables:
        errors.append("Tableau Markdown absent.")
    for table in tables:
        headers = table.get("headers", [])
        rows = table.get("rows", [])
        if not headers or any(not header for header in headers):
            errors.append("Les en-têtes du tableau doivent être non vides.")
        if not rows:
            errors.append("Le tableau doit contenir au moins une ligne de données.")
        if any(len(row) != len(headers) for row in rows):
            errors.append("Chaque ligne du tableau doit avoir le même nombre de colonnes que les en-têtes.")
    return {"valid": not errors, "errors": errors, "tables": len(tables)}


def markdown_to_plain_text(text: str) -> str:
    """Produit une version lisible par la synthèse vocale et les vieilles bulles."""
    rendered = []
    for block in parse_markdown(text):
        if block["type"] == "table":
            rows = [block["headers"]] + block["rows"]
            rendered.extend(" | ".join(row) for row in rows)
        elif block["type"] == "list":
            rendered.extend(f"- {item}" for item in block["items"])
        elif block["type"] == "code":
            rendered.append(block["text"])
        else:
            rendered.append(block["text"])
    return "\n".join(rendered)
