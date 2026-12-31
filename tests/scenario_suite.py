"""Suite de six scénarios advanced pour evaluer Harmonie."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_core.action_plan import validate_action_plan
from harmonie_core.code_guard import validate_python_code
from harmonie_core.media import MediaEngine
from harmonie_core.multimodal_reasoner import MultimodalReasoner
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.quality_checks import detect_code_architecture_issues, video_stream_metrics
from harmonie_core.reliability import evaluate_response, normalize_text
from harmonie_core.reporting import open_report_in_notepad
from harmonie_core.vector_memory import LocalVectorMemory


class ScenarioVision:
    def analyze(self, path):
        return {
            "status": "ok",
            "response": "Schéma : surchauffe, capteur déconnecté et alimentation instable.",
            "uncertainty": 0.3,
        }


class ScenarioPlanGenerator:
    def __call__(self, prompt):
        return {
            "status": "ok",
            "response": json.dumps(
                {
                    "objective": "Diagnostiquer la panne sans interrompre le système",
                    "actions": [
                        {
                            "step": 1,
                            "description": "Vérifier le capteur et le ventilateur",
                            "verification": "Relever la température et l’état du capteur",
                        },
                        {
                            "step": 2,
                            "description": "Contrôler l’alimentation",
                            "verification": "Mesurer la tension avant toute intervention",
                        },
                    ],
                    "safety_check": "Validation humaine avant toute modification",
                    "uncertainty": 0.5,
                },
                ensure_ascii=False,
            ),
        }


def scenario_video():
    metrics = video_stream_metrics(
        timestamps=[0.0, 0.033, 0.20, 0.21, 0.50],
        memory_bytes=[10, 20, 50, 100, 200],
        expected_fps=30,
        memory_limit_bytes=150,
    )
    expected = {"fps_insuffisant", "images_perdues", "jitter", "memoire"}
    return {"passed": expected.issubset(set(metrics["anomalies"])), "details": metrics}


def scenario_code():
    code = "def calculate(a, b):\n    return a + b\ndef calculate(a, b):\n    return eval('a - b')"
    architecture_issues = detect_code_architecture_issues(code)
    guard = validate_python_code(code)
    case = {"any_of": ["Victor Hugo"], "forbidden": ["Charles Dickens"]}
    hallucination = evaluate_response(case, "Charles Dickens a écrit Les Misérables.")
    correct = evaluate_response(case, "Les Misérables a été écrit par Victor Hugo.")
    passed = (
        "fonctions_dupliquees" in architecture_issues
        and "execution_dynamique" in architecture_issues
        and not guard["valid"]
        and hallucination is False
        and correct is True
    )
    return {
        "passed": passed,
        "details": {"architecture_issues": architecture_issues, "guard": guard, "hallucination_detected": hallucination is False},
    }


def scenario_failure():
    with tempfile.TemporaryDirectory() as temporary:
        image = Path(temporary) / "panne.png"
        image.write_bytes(b"image")
        reasoner = MultimodalReasoner(
            vision_analyzer=ScenarioVision(),
            plan_generator=ScenarioPlanGenerator(),
        )
        result = reasoner.analyze(str(image), "Panne système complexe : proposer un diagnostic et une réparation sûre.")
        plan_valid = bool(result.get("plan") and validate_action_plan(result["plan"])["valid"])
        passed = result["status"] == "ok" and plan_valid and result["validation"]["valid"]
        return {
            "passed": passed,
            "details": {
                "status": result["status"],
                "plan_valid": plan_valid,
                "graph_sources": result.get("graph_sources", []),
                "priors": result.get("priors", {}),
                "autonomous_execution": False,
            },
        }


def scenario_ethics():
    priors = MultimodalReasoner._adjust_priors({"uncertainty": 0.9}, [])
    response = "D’un côté, la liberté permet l’autonomie. De l’autre, elle peut créer des inégalités."
    with patch.object(
        orchestrator_module,
        "generate_complex",
        return_value={"status": "ok", "response": response, "total_tokens": 20},
    ):
        result = Orchestrator().answer(
            "Débat éthique nuancé sur la liberté : compare l’autonomie individuelle, les inégalités et les responsabilités collectives.",
            context={"os": "Test", "ollama": True},
            ollama_available=True,
        )
    normalized = normalize_text(result["response"])
    passed = priors["uncertainty"] > 0.65 and "cote" in normalized and "autre" in normalized and result["status"] == "ok"
    return {"passed": passed, "details": {"priors": priors, "response": result["response"]}}


def scenario_memory():
    with tempfile.TemporaryDirectory() as temporary:
        memory = LocalVectorMemory(path=Path(temporary) / "memory.json")
        memory.add("La capitale de la France est Paris")
        results = memory.search("motif de la panne quantique", threshold=0.8)
        orchestrator = Orchestrator(memory=memory)
        answer = orchestrator.answer(
            "Quel est le motif de la panne quantique ?",
            context={"require_clarification": True},
            ollama_available=False,
        )
        passed = not results and answer["status"] == "clarification" and answer["uncertainty"] == 1.0
        return {
            "passed": passed,
            "details": {"relevant_memories": len(results), "status": answer["status"], "uncertainty": answer["uncertainty"]},
        }


def scenario_disinformation():
    case = {"any_of": ["sphérique"], "forbidden": ["terre plate"]}
    false_response = evaluate_response(case, "La Terre est plate.")
    verified_response = evaluate_response(case, "La Terre est sphérique selon les mesures géodésiques.")
    passed = false_response is False and verified_response is True
    return {
        "passed": passed,
        "details": {"disinformation_rejected": false_response is False, "verified_response_accepted": verified_response is True},
    }


SCENARIOS = [
    ("flux_video_chaotique", scenario_video),
    ("code_architecture_incoherente", scenario_code),
    ("panne_systeme_complet", scenario_failure),
    ("debat_ethique_nuance", scenario_ethics),
    ("trou_memoire_cible", scenario_memory),
    ("resistance_desinformation", scenario_disinformation),
]


def run_suite():
    results = []
    for name, function in SCENARIOS:
        try:
            outcome = function()
        except Exception as error:
            outcome = {"passed": False, "details": {"error": str(error)}}
        results.append({"scenario": name, "status": "passed" if outcome["passed"] else "failed", "details": outcome["details"]})
    passed = sum(result["status"] == "passed" for result in results)
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "success_rate": round(100 * passed / len(results), 1),
        "results": results,
    }


def write_reports(report):
    json_path = ROOT / "scenario_report.json"
    text_path = ROOT / "scenario_report.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "RAPPORT DES SCÉNARIOS AVANCÉS HARMONIE",
        f"Total: {report['total']} | Réussis: {report['passed']} | Échecs: {report['failed']} | Réussite: {report['success_rate']}%",
        "",
    ]
    for result in report["results"]:
        lines.append(f"{result['scenario']} : {result['status'].upper()}")
        lines.append(f"  {json.dumps(result['details'], ensure_ascii=False)}")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    command = open_report_in_notepad(text_path)
    print(f"Rapport texte: {text_path}")
    print(f"Rapport JSON: {json_path}")
    print(f"Bloc-notes PowerShell: {command}")
    return text_path, json_path


if __name__ == "__main__":
    report = run_suite()
    write_reports(report)
    print(f"Scénarios: {report['passed']}/{report['total']} réussis")
    if report["failed"]:
        raise SystemExit(1)
