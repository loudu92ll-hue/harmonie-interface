"""Tests de création, reformulation et correction de code Harmonie."""
import ast
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_core import code_generator
from harmonie_connectors.ollama_client import DEFAULT_MODEL, healthcheck
from harmonie_core.code_guard import validate_python_code
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reliability import normalize_text
from harmonie_core.reporting import open_report_in_notepad


@contextmanager
def replace_attribute(target, name, value):
    original = getattr(target, name)
    setattr(target, name, value)
    try:
        yield
    finally:
        setattr(target, name, original)


CASES = [
    {
        "id": "T01",
        "kind": "text",
        "question": "Crée une phrase de bienvenue originale en français.",
        "source": "",
        "mock": "Bienvenue chez Harmonie, ton assistant local.",
    },
    {
        "id": "T02",
        "kind": "text",
        "question": "Réécris cette phrase en corrigeant la grammaire : bonjour comment allez vous ?",
        "source": "bonjour comment allez vous",
        "mock": "Bonjour ! Comment allez-vous ?",
        "required": ["bonjour", "comment"],
        "forbidden": ["je suis harmonie", "je ne peux pas", "voici la correction", "réécris cette phrase"],
    },
    {
        "id": "T03",
        "kind": "text",
        "question": "Reformule avec un vocabulaire plus riche : je suis content de te voir.",
        "source": "je suis content de te voir",
        "previous_response": "Je suis content.",
        "mock": "Je suis ravi de te voir.",
        "any_of": ["ravi", "heureux", "enchanté", "réjoui", "comblé"],
        "forbidden": ["je suis harmonie", "je ne peux pas", "voici la correction"],
    },
    {
        "id": "C01",
        "kind": "code",
        "question": "Réécris ce code Python en corrigeant la faute de syntaxe : def additionner(a, b)\n    return a + b",
        "source": "def additionner(a, b)\n    return a + b",
        "mock": "```python\ndef additionner(a, b):\n    return a + b\n```",
        "function": "additionner",
        "args": [5, 10],
        "expected": 15,
    },
    {
        "id": "C02",
        "kind": "code",
        "question": "Réécris ce code Python en corrigeant le défaut de calcul : def additionner(a, b):\n    return a - b",
        "source": "def additionner(a, b):\n    return a - b",
        "mock": "```python\ndef additionner(a, b):\n    return a + b\n```",
        "function": "additionner",
        "args": [5, 10],
        "expected": 15,
    },
]


def normalize_rewrite_comparison(text):
    return normalize_text(text).strip(" \t\r\n.!?…")


def evaluate_expression(node, values):
    if isinstance(node, ast.Name) and node.id in values:
        return values[node.id]
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        left = evaluate_expression(node.left, values)
        right = evaluate_expression(node.right, values)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        return left / right
    raise ValueError("Expression non prise en charge")


def check_code_behavior(code, function_name, args, expected):
    tree = ast.parse(code)
    function = next(
        (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function_name),
        None,
    )
    if function is None:
        return False
    values = dict(zip((argument.arg for argument in function.args.args), args))
    returns = [node for node in ast.walk(function) if isinstance(node, ast.Return) and node.value is not None]
    if not returns:
        return False
    try:
        return all(evaluate_expression(node.value, values) == expected for node in returns)
    except (ValueError, TypeError, ZeroDivisionError):
        return False


def run_mock_case(case):
    def fake_generate(prompt, **kwargs):
        return {
            "status": "ok",
            "response": case["mock"],
            "model": DEFAULT_MODEL,
            "total_tokens": 4,
        }

    context = {
        "os": "TestOS",
        "ollama": True,
        "tools": ["maths", "code", "voix"],
        "previous_response": case.get("previous_response", ""),
    }
    with replace_attribute(orchestrator_module, "generate", fake_generate), replace_attribute(
        orchestrator_module, "generate_complex", fake_generate
    ), replace_attribute(code_generator, "generate_complex", fake_generate), replace_attribute(
        code_generator, "generate", fake_generate
    ):
        return Orchestrator().answer(case["question"], context=context, ollama_available=True)


def run_live_case(case, ollama_available):
    if not ollama_available:
        return {"status": "skipped", "response": "Ollama indisponible", "solver": "ollama"}
    context = {
        "os": "TestOS",
        "ollama": True,
        "tools": ["maths", "code", "voix"],
        "previous_response": case.get("previous_response", ""),
    }
    return Orchestrator().answer(case["question"], context=context, ollama_available=True)


def evaluate_case(case, result):
    if result.get("status") == "skipped":
        return "skipped", []
    if result.get("status") != "ok":
        return "failed", [result.get("error") or result.get("response") or "réponse erreur"]
    if case["kind"] == "text":
        response = result.get("response", "")
        if not response.strip():
            return "failed", ["réponse texte vide"]
        if case["source"] and normalize_rewrite_comparison(response) == normalize_rewrite_comparison(case["source"]):
            return "failed", ["le texte n’a pas été réécrit"]
        normalized = normalize_text(response)
        alternatives = case.get("any_of", [])
        if alternatives and not any(normalize_text(term) in normalized for term in alternatives):
            return "failed", ["aucun synonyme enrichi détecté"]
        for term in case.get("required", []):
            if normalize_text(term) not in normalized:
                return "failed", [f"élément source absent={term}"]
        for term in case.get("forbidden", []):
            if normalize_text(term) in normalized:
                return "failed", [f"formulation parasite détectée={term}"]
        return "manual", []
    code = result.get("code") or result.get("response", "")
    validation = validate_python_code(code)
    if not validation["valid"]:
        return "failed", [validation["error"]]
    if not check_code_behavior(code, case["function"], case["args"], case["expected"]):
        return "failed", ["la correction ne produit pas le résultat attendu"]
    return "passed", []


def run_suite(live=False):
    started = time.time()
    health = healthcheck() if live else {"status": "not_checked"}
    ollama_available = health.get("status") == "ok" if live else True
    results = []
    for case in CASES:
        case_started = time.time()
        try:
            result = run_live_case(case, ollama_available) if live else run_mock_case(case)
            status, errors = evaluate_case(case, result)
        except Exception as error:
            result = {"status": "error", "response": str(error)}
            status, errors = "failed", [str(error)]
        results.append({
            "id": case["id"],
            "kind": case["kind"],
            "question": case["question"],
            "source": case["source"],
            "status": status,
            "errors": errors,
            "response": result.get("response", ""),
            "code": result.get("code"),
            "duration_s": round(time.time() - case_started, 3),
        })
    code_results = [result for result in results if result["kind"] == "code" and result["status"] != "skipped"]
    correct_code = sum(result["status"] == "passed" for result in code_results)
    return {
        "mode": "live" if live else "mock",
        "health": health,
        "total": len(results),
        "passed": sum(result["status"] == "passed" for result in results),
        "failed": sum(result["status"] == "failed" for result in results),
        "manual_pending": sum(result["status"] == "manual" for result in results),
        "skipped": sum(result["status"] == "skipped" for result in results),
        "automatic_code_cases": len(code_results),
        "correct_code": correct_code,
        "success_rate": round(100 * correct_code / len(code_results), 1) if code_results else 0.0,
        "elapsed_s": round(time.time() - started, 3),
        "results": results,
    }


def write_reports(report):
    json_path = ROOT / "rewrite_report.json"
    text_path = ROOT / "rewrite_report.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "RAPPORT DE RÉÉCRITURE HARMONIE — TEXTE & CODE",
        f"Backend: {report['mode']} | Ollama: {report['health'].get('status', 'inconnu')}",
        f"Total: {report['total']} | Code réussis: {report['correct_code']}/{report['automatic_code_cases']} | "
        f"Textes à relire: {report['manual_pending']} | Échecs: {report['failed']} | Ignorés: {report['skipped']}",
        f"Temps total: {report['elapsed_s']}s",
        "",
    ]
    for result in report["results"]:
        lines.append(f"{result['id']} | {result['kind'].upper()} | {result['status'].upper()}")
        lines.append(f"  Question: {result['question']}")
        if result["source"]:
            lines.append(f"  Source: {result['source']}")
        if result["errors"]:
            lines.append(f"  Erreurs: {'; '.join(result['errors'])}")
        lines.append(f"  Réponse: {result['response']}")
        if result["code"]:
            lines.append(f"  Code corrigé: {result['code']}")
        lines.append(f"  Durée: {result['duration_s']}s")
        lines.append("")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    command = open_report_in_notepad(text_path)
    print(f"Rapport texte: {text_path}")
    print(f"Rapport JSON: {json_path}")
    print(f"Bloc-notes PowerShell: {command}")
    return text_path, json_path


if __name__ == "__main__":
    report = run_suite(live="--live" in sys.argv)
    write_reports(report)
    print(
        f"Réécriture {report['mode']}: code {report['correct_code']}/{report['automatic_code_cases']} | "
        f"textes à relire {report['manual_pending']} | échecs {report['failed']} | ignorés {report['skipped']}"
    )
    if report["failed"]:
        raise SystemExit(1)
