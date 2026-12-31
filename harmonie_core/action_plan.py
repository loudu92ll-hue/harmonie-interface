"""Validation stricte des plans d’actions avec adaptateur Outlines optionnel."""
import re
from typing import Any, Dict, Optional


FORBIDDEN_ACTION_PATTERNS = [
    re.compile(r"\brm\s+-rf\b", re.IGNORECASE),
    re.compile(r"\bformat\b", re.IGNORECASE),
    re.compile(r"\bshutdown\b", re.IGNORECASE),
    re.compile(r"\bdel\s+/[fsq]\b", re.IGNORECASE),
]


def validate_action_plan(plan: Any) -> Dict[str, Any]:
    errors = []
    if not isinstance(plan, dict):
        return {"valid": False, "errors": ["Le plan doit être un objet JSON."]}
    if not isinstance(plan.get("objective"), str) or not plan["objective"].strip():
        errors.append("L’objectif est obligatoire.")
    actions = plan.get("actions")
    if not isinstance(actions, list) or not actions:
        errors.append("Le plan doit contenir au moins une action.")
        actions = []
    for index, action in enumerate(actions, 1):
        if not isinstance(action, dict):
            errors.append(f"Action {index} invalide.")
            continue
        if not isinstance(action.get("step"), int) or isinstance(action.get("step"), bool) or action.get("step") != index:
            errors.append(f"L’étape {index} doit être numérotée séquentiellement.")
        for key in ("description", "verification"):
            if not isinstance(action.get(key), str) or not action[key].strip():
                errors.append(f"Action {index} : {key} obligatoire.")
        action_text = f"{action.get('description', '')} {action.get('verification', '')}"
        if any(pattern.search(action_text) for pattern in FORBIDDEN_ACTION_PATTERNS):
            errors.append(f"Action {index} contient une opération dangereuse.")
    if not isinstance(plan.get("safety_check"), str) or not plan["safety_check"].strip():
        errors.append("La vérification de sécurité est obligatoire.")
    uncertainty = plan.get("uncertainty")
    if not isinstance(uncertainty, (int, float)) or isinstance(uncertainty, bool) or not 0 <= uncertainty <= 1:
        errors.append("L’incertitude doit être comprise entre 0 et 1.")
    return {"valid": not errors, "errors": errors}


class OutlinesPlanValidator:
    """Utilise un validateur Outlines enfichable, avec repli sur le schéma strict local."""

    def __init__(self, validator=None):
        self.validator = validator

    def validate(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        local = validate_action_plan(plan)
        if not local["valid"]:
            return {**local, "backend": "schema_local"}
        if self.validator is None:
            return {**local, "backend": "schema_local_compatible_outlines"}
        try:
            result = self.validator(plan)
        except Exception as error:
            return {"valid": False, "errors": [f"Validateur Outlines : {error}"], "backend": "outlines"}
        if result is None or result is True:
            return {**local, "backend": "outlines"}
        if result is False:
            return {"valid": False, "errors": ["Plan refusé par Outlines."], "backend": "outlines"}
        if isinstance(result, dict):
            return {**result, "backend": "outlines"}
        return {"valid": False, "errors": ["Réponse du validateur Outlines invalide."], "backend": "outlines"}
