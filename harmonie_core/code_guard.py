"""Garde-fous symboliques pour le code Python généré."""
import ast
from typing import Dict, Any


DANGEROUS_IMPORTS = {
    "os", "sys", "subprocess", "socket", "shutil", "pathlib", "importlib", "builtins",
}
DANGEROUS_CALLS = {"eval", "exec", "compile", "__import__", "open"}


def validate_python_code(code: str) -> Dict[str, Any]:
    """Valide la syntaxe et bloque les opérations externes dangereuses."""
    if not code or not code.strip():
        return {"valid": False, "error": "Code vide"}
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return {"valid": False, "error": f"Syntaxe Python invalide : {error}"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in DANGEROUS_IMPORTS:
                    return {"valid": False, "error": f"Import non autorisé : {alias.name}"}
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in DANGEROUS_IMPORTS:
                return {"valid": False, "error": f"Import non autorisé : {node.module}"}
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in DANGEROUS_CALLS:
                return {"valid": False, "error": f"Appel non autorisé : {node.func.id}"}
    return {"valid": True, "error": None}
