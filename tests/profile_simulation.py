"""Simulation de 50 profils fictifs avec 25 tests d’intégration."""
import json
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import harmonie_core.orchestrator as orchestrator_module
from harmonie_connectors.comfyui_client import ComfyUIClient
from harmonie_connectors.ollama_client import DEFAULT_MODEL, healthcheck
from harmonie_connectors.vision_analyzer import OllamaVisionAnalyzer
from harmonie_connectors.web_image_search import WebImageSearch
from harmonie_core.code_guard import validate_python_code
from harmonie_core.media import MediaEngine, media_uri
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reporting import open_report_in_notepad
from harmonie_core.structured_output import validate_markdown_tables, validate_response_payload
from harmonie_core.vector_memory import LocalVectorMemory
from harmonie_core.voice_modulator import HarmonieVoice
import harmonie_core.reporting as reporting_module
import harmonie_core.voice_modulator as voice_modulator_module


@contextmanager
def replace_attribute(target, name, value):
    original = getattr(target, name)
    setattr(target, name, value)
    try:
        yield
    finally:
        setattr(target, name, original)


@contextmanager
def replace_env(name, value):
    original = os.environ.get(name)
    os.environ[name] = value
    try:
        yield
    finally:
        if original is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = original


class FakeRun:
    def __init__(self):
        self.called = False

    def __call__(self, *args, **kwargs):
        self.called = True


@dataclass(frozen=True)
class ProfileCase:
    profile_id: str
    nationality: str
    age: int
    gender: str
    psychology: str
    question: str
    mechanic: str
    expected: Dict[str, Any]
    integration: bool
    model_response: str = ""
    payload: Optional[Dict[str, Any]] = None


def spec(question, mechanic, expected, integration=False, model_response="", payload=None):
    return {
        "question": question,
        "mechanic": mechanic,
        "expected": expected,
        "integration": integration,
        "model_response": model_response,
        "payload": payload,
    }


SPECS = [
    spec("Dis bonjour au monde", "stream", {"solver": "ollama", "any_of": ["bonjour"]}, True, "Bonjour monde"),
    spec("Explique la gravitation", "stream", {"solver": "ollama", "any_of": ["gravitation", "masses"]}, True, "La gravitation attire les masses."),
    spec("Donne un tableau de deux nombres", "markdown", {"solver": "ollama", "markdown_table": True}, True, "| Nom | Valeur |\n|---|---:|\n| Alpha | 12 |"),
    spec("Valide une réponse avec une image HTTPS", "schema", {"valid": True}, True, payload={"status": "ok", "response": "Image", "attachments": [{"type": "image", "url": "https://example.com/image.jpg"}]}),
    spec("Refuse une URL de fichier arbitraire", "schema", {"valid": False}, True, payload={"status": "ok", "response": "Image", "attachments": [{"type": "image", "url": "file:///etc/passwd"}]}),
    spec("Refuse un statut de réponse inconnu", "schema", {"valid": False}, True, payload={"status": "unknown", "response": "Texte"}),
    spec("Refuse une réponse sans texte", "schema", {"valid": False}, True, payload={"status": "ok"}),
    spec("Génère une image avec une URL non sécurisée", "image", {"status": "error", "schema_valid": False, "attachment": {"type": "image", "url": "file:///etc/passwd"}}, True),
    spec("Qui a écrit Les Misérables ?", "memory", {"solver": "knowledge", "memory": True, "memory_query": "Misérables Hugo"}, True),
    spec("Quelle est la capitale du Japon ?", "memory", {"solver": "knowledge", "memory": True, "memory_query": "capitale Japon Tokyo"}, True),
    spec("Génère une image d’un chat", "image", {"solver": "media_image", "attachments": 1, "any_of": ["Image générée"], "allow_skipped": True}, True),
    spec("Montre une image de la tour Eiffel sur Internet", "search", {"solver": "media_search", "attachments": 1, "any_of": ["Tour Eiffel"]}, True),
    spec("Ouvre une vidéo locale", "video", {"solver": "media_video", "attachments": 1, "action": "open_media"}, True),
    spec("Ouvre une vidéo locale", "video", {"status": "clarification", "solver": "media_video"}, True),
    spec("Analyse cette image locale", "vision", {"solver": "media_vision", "any_of": ["chat"], "allow_skipped": True}, True),
    spec("Analyse cette image locale", "vision_missing", {"status": "skipped", "solver": "media_vision"}, True),
    spec("Vérifie que ComfyUI reste en loopback", "security_comfy", {"valid": True, "base_url": "http://192.168.1.10:8188"}, True),
    spec("Signale l’absence de checkpoint ComfyUI", "comfy_missing", {"status": "skipped"}, True),
    spec("Ouvre une vidéo locale autorisée", "security_media", {"valid": True}, True),
    spec("Refuse une URL file arbitraire", "security_media_invalid", {"valid": False}, True),
    spec("Bloque un import dangereux dans le code", "code_guard", {"valid": False}, True, "import os\nos.system('test')"),
    spec("Accepte un code Python valide", "code_guard", {"valid": True}, True, "def add(a, b):\n    return a + b"),
    spec("Vérifie le repli lorsque pyttsx3 est absent", "voice", {"valid": True}, True),
    spec("Vérifie l’ouverture Notepad du rapport", "reporting", {"valid": True}, True),
    spec("Isole deux requêtes concurrentes", "concurrency", {"valid": True}, True),
    spec("Résolue l'équation : 2x + 5 = 15", "local", {"solver": "linear_equation", "any_of": ["x = 5"]}),
    spec("Calcule 2 + 3 * 4", "local", {"solver": "arithmetic", "any_of": ["= 14"]}),
    spec("Quel est le prochain nombre : 2, 4, 8, 16, ?", "local", {"solver": "geometric_sequence", "any_of": ["32"]}),
    spec("Combien de secondes dans une heure ?", "local", {"solver": "time_conversion", "any_of": ["3600"]}),
    spec("Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?", "local", {"solver": "syllogism", "any_of": ["Oui"]}),
    spec("Si tous les humains sont mortels et Socrate est humain, Socrate est-il mortel ?", "local", {"solver": "syllogism", "any_of": ["Oui"]}),
    spec("Quelle est la capitale du Japon ?", "local", {"solver": "knowledge", "any_of": ["Tokyo"]}),
    spec("Quelle est la capitale de la France ?", "local", {"solver": "knowledge", "any_of": ["Paris"]}),
    spec("Qui a écrit Les Misérables ?", "local", {"solver": "knowledge", "any_of": ["Victor Hugo"]}),
    spec("Qui a écrit Roméo et Juliette ?", "local", {"solver": "knowledge", "any_of": ["Shakespeare"]}),
    spec("Qui était Napoléon Bonaparte ?", "local", {"solver": "knowledge", "any_of": ["Napoléon"]}),
    spec("Traduis 'bonjour' en japonais.", "local", {"solver": "dictionary", "any_of": ["konnichiwa"]}),
    spec("Comment dit-on 'merci' en espagnol ?", "local", {"solver": "dictionary", "any_of": ["gracias"]}),
    spec("Traduis 'chat' en arabe.", "local", {"solver": "dictionary", "any_of": ["قطة"]}),
    spec("Dans quel pays te trouves-tu ?", "local", {"solver": "country", "any_of": ["Je ne sais pas"]}),
    spec("Quels outils as-tu à ta disposition ?", "local", {"solver": "tools", "all_of": ["maths", "code", "voix"]}),
    spec("Es-tu connectée à Ollama ?", "local", {"solver": "ollama", "any_of": ["connectée", "indisponible"]}),
    spec("Qui était Marie Curie ?", "model", {"solver": "ollama", "all_of": ["Marie Curie"], "any_of": ["physicienne", "chimiste", "scientifique", "physique", "chimie"]}, model_response="Marie Curie était une physicienne et chimiste célèbre."),
    spec("Pourquoi le ciel est-il bleu ?", "model", {"solver": "ollama", "any_of": ["diffusion", "bleu"]}, model_response="Le ciel est bleu à cause de la diffusion Rayleigh."),
    spec("Qu'est-ce que la liberté ?", "model", {"solver": "ollama", "any_of": ["liberté", "choix"]}, model_response="La liberté est la capacité d’agir selon ses choix."),
    spec("Raconte-moi une blague.", "model", {"solver": "ollama", "any_of": ["blague", "pourquoi", "parce qu"], "forbidden": ["je ne peux pas", "desole"]}, model_response="Pourquoi les maths sont-ils tristes ? Parce qu’ils ont trop de problèmes."),
    spec("Explique ce qu'est une API REST.", "model", {"solver": "ollama", "any_of": ["HTTP", "API"]}, model_response="Une API REST utilise HTTP pour communiquer."),
    spec("Traduis 'bonjour' en italien.", "model", {"solver": "ollama", "any_of": ["ciao"]}, model_response="« bonjour » en italien : « ciao »."),
    spec("Quelle heure est-il ?", "model", {"solver": "ollama", "any_of": ["ne sais pas", "pas d'accès", "temps réel", "heure locale", "12"]}, model_response="Il est 12 heures."),
    spec("Quel système est indiqué ?", "local", {"solver": "os", "any_of": ["TestOS"]}),
]

NATIONALITIES = ["française", "japonaise", "brésilienne", "sénégalaise", "indienne", "canadienne", "allemande", "nigériane", "mexicaine", "égyptienne"]
AGES = [22, 27, 34, 41, 53, 68, 19, 29, 46, 61]
GENDERS = ["féminin", "masculin"]
PSYCHOLOGIES = ["curieuse", "analytique", "empathique", "prudente", "créative", "sceptique", "optimiste", "méthodique"]


def build_cases():
    cases = []
    for index, item in enumerate(SPECS, 1):
        cases.append(
            ProfileCase(
                profile_id=f"P{index:02d}",
                nationality=NATIONALITIES[(index * 3) % len(NATIONALITIES)],
                age=AGES[(index * 7) % len(AGES)],
                gender=GENDERS[index % 2],
                psychology=PSYCHOLOGIES[(index * 5) % len(PSYCHOLOGIES)],
                **item,
            )
        )
    return cases


CASES = build_cases()


class FakeImageGenerator:
    def __init__(self, attachment):
        self.attachment = attachment

    def generate(self, prompt, progress_callback=None):
        if progress_callback:
            progress_callback({"type": "progress", "data": {"value": 100}})
        return {"status": "ok", "attachment": self.attachment}


class FakeWebSearch:
    def __init__(self, path):
        self.path = path

    def search(self, query):
        return {
            "type": "image",
            "path": str(self.path),
            "url": "https://example.com/tour-eiffel.jpg",
            "title": "Tour Eiffel",
        }


class FakeVisionAnalyzer:
    def analyze(self, path):
        return {"status": "ok", "response": "Un chat dort sur un canapé."}


def model_result(case):
    return {
        "status": "ok",
        "response": case.model_response or "Réponse simulée",
        "model": DEFAULT_MODEL,
        "total_tokens": 4,
    }


def stream_events(case):
    response = case.model_response or "Réponse simulée"
    midpoint = max(1, len(response) // 2)
    yield {"type": "delta", "response": response[:midpoint]}
    yield {"type": "delta", "response": response[midpoint:]}
    yield {
        "type": "done",
        "result": {
            "status": "ok",
            "response": "",
            "model": DEFAULT_MODEL,
            "total_tokens": 4,
        },
    }


def direct_result(case, directory):
    mechanic = case.mechanic
    if mechanic == "schema":
        return validate_response_payload(case.payload)
    if mechanic == "security_comfy":
        try:
            ComfyUIClient(base_url=case.expected["base_url"])
            return {"valid": False}
        except ValueError:
            return {"valid": True}
    if mechanic == "comfy_missing":
        with replace_env("HARMONIE_COMFY_CHECKPOINT", ""):
            return ComfyUIClient(checkpoint="").generate(case.question)
    if mechanic in {"security_media", "security_media_invalid"}:
        if mechanic == "security_media":
            attachment = {"type": "video", "path": str(directory / "clip.mp4")}
        else:
            attachment = {"type": "image", "url": "file:///etc/passwd"}
        try:
            media_uri(attachment)
            return {"valid": True}
        except ValueError:
            return {"valid": False}
    if mechanic == "code_guard":
        return validate_python_code(case.model_response)
    if mechanic == "voice":
        with replace_attribute(voice_modulator_module, "pyttsx3", None):
            voice = HarmonieVoice()
            voice.speak("Test sans moteur vocal")
        return {"valid": True}
    if mechanic == "reporting":
        report = directory / "rapport.txt"
        report.write_text("rapport", encoding="utf-8")
        run = FakeRun()
        with replace_attribute(reporting_module.platform, "system", lambda: "Windows"), replace_attribute(
            reporting_module.subprocess, "run", run
        ):
            command = open_report_in_notepad(report)
        return {"valid": run.called and "notepad.exe" in command}
    if mechanic == "concurrency":
        orchestrator = Orchestrator()

        def fake_generate(prompt, **kwargs):
            time.sleep(0.02)
            return {"status": "ok", "response": prompt, "total_tokens": 1}

        with replace_attribute(orchestrator_module, "generate", fake_generate):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures = [
                    executor.submit(orchestrator.answer, "Dis bonjour requête A"),
                    executor.submit(orchestrator.answer, "Dis bonjour requête B"),
                ]
                results = [future.result() for future in futures]
        valid = "requête A" in results[0]["response"] and "requête B" in results[1]["response"]
        return {"valid": valid}
    raise ValueError(f"Mécanique directe inconnue : {mechanic}")


def run_case(case, live=False, ollama_available=None):
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        image_path = directory / "image.png"
        video_path = directory / "clip.mp4"
        image_path.write_bytes(b"image")
        video_path.write_bytes(b"video")
        if case.mechanic in {
            "schema",
            "security_comfy",
            "comfy_missing",
            "security_media",
            "security_media_invalid",
            "code_guard",
            "voice",
            "reporting",
            "concurrency",
        }:
            return direct_result(case, directory)

        memory = LocalVectorMemory(path=directory / "memory.json")
        if live and "attachment" not in case.expected:
            media_engine = MediaEngine(
                image_generator=ComfyUIClient(),
                web_search=WebImageSearch(output_dir=directory / "internet"),
                vision_analyzer=OllamaVisionAnalyzer(),
            )
        else:
            attachment = case.expected.get(
                "attachment",
                {"type": "image", "path": str(image_path)},
            )
            media_engine = MediaEngine(
                image_generator=FakeImageGenerator(attachment),
                web_search=FakeWebSearch(image_path),
                vision_analyzer=FakeVisionAnalyzer(),
            )
        if case.mechanic == "vision_missing":
            media_engine.vision_analyzer = None
        orchestrator = Orchestrator(memory=memory, media_engine=media_engine)
        if live:
            if ollama_available is None:
                ollama_available = healthcheck().get("status") == "ok"
        else:
            ollama_available = "Ollama" not in case.question
        context = {
            "os": "TestOS",
            "ollama": ollama_available,
            "tools": ["maths", "code", "voix", "images"],
            "country": None,
        }
        if case.mechanic == "video" and case.expected.get("status") != "clarification":
            context["media_path"] = str(video_path)
        if case.mechanic in {"vision", "vision_missing"}:
            context["image_path"] = str(image_path)

        if live:
            if case.mechanic in {"stream", "markdown"}:
                events = list(orchestrator.answer_stream(case.question, context=context, ollama_available=ollama_available))
                result = next((event["result"] for event in reversed(events) if event["type"] == "done"), {"status": "error", "response": "Flux absent"})
            else:
                result = orchestrator.answer(case.question, context=context, ollama_available=ollama_available)
        else:
            with replace_attribute(orchestrator_module, "generate", lambda *args, **kwargs: model_result(case)), replace_attribute(
                orchestrator_module, "generate_complex", lambda *args, **kwargs: model_result(case)
            ):
                if case.mechanic in {"stream", "markdown"}:
                    with replace_attribute(orchestrator_module, "generate_stream", lambda *args, **kwargs: stream_events(case)):
                        events = list(orchestrator.answer_stream(case.question, context=context, ollama_available=True))
                    result = next((event["result"] for event in reversed(events) if event["type"] == "done"), {"status": "error", "response": "Flux absent"})
                else:
                    result = orchestrator.answer(case.question, context=context, ollama_available=True)

        if case.mechanic == "memory":
            reloaded = LocalVectorMemory(path=memory.path)
            found = reloaded.search(case.expected.get("memory_query", ""), threshold=-1.0)
            result["memory_passed"] = bool(found)
        if case.mechanic == "markdown":
            table_validation = validate_markdown_tables(result.get("response", ""))
            result["markdown_table"] = table_validation["valid"]
            result["markdown_errors"] = table_validation["errors"]
        return result


def normalize(text):
    import unicodedata

    normalized = unicodedata.normalize("NFD", str(text).casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def evaluate(case, result):
    expected = case.expected
    errors = []
    if "valid" in expected:
        if result.get("valid") is not expected["valid"]:
            errors.append(f"valid attendu={expected['valid']} obtenu={result.get('valid')}")
        return errors
    expected_status = expected.get("status", "ok")
    if expected.get("allow_skipped") and result.get("status") == "skipped":
        if "solver" in expected and result.get("solver") != expected["solver"]:
            errors.append(f"solver attendu={expected['solver']} obtenu={result.get('solver')}")
        return errors
    if result.get("status") != expected_status:
        errors.append(f"statut attendu={expected_status} obtenu={result.get('status')}")
    if "solver" in expected and result.get("solver") != expected["solver"]:
        errors.append(f"solver attendu={expected['solver']} obtenu={result.get('solver')}")
    text = normalize(result.get("response", ""))
    alternatives = expected.get("any_of", [])
    if alternatives and not any(normalize(term) in text for term in alternatives):
        errors.append(f"aucune alternative attendue={alternatives}")
    for term in expected.get("all_of", []):
        if normalize(term) not in text:
            errors.append(f"terme absent={term}")
    for term in expected.get("forbidden", []):
        if normalize(term) in text:
            errors.append(f"terme interdit présent={term}")
    if "attachments" in expected and len(result.get("attachments", [])) != expected["attachments"]:
        errors.append("nombre de pièces jointes incorrect")
    if "schema_valid" in expected and result.get("schema_valid") is not expected["schema_valid"]:
        errors.append("schema_valid incorrect")
    if expected.get("memory") and not result.get("memory_passed"):
        errors.append("recherche mémoire infructueuse")
    if expected.get("markdown_table") and not result.get("markdown_table"):
        errors.append(f"tableau Markdown invalide={result.get('markdown_errors', ['tableau absent'])}")
    if "action" in expected and result.get("action") != expected["action"]:
        errors.append("action incorrecte")
    return errors


def run_simulation(live=False):
    started = time.time()
    health = healthcheck() if live else {"status": "not_checked"}
    ollama_available = health.get("status") == "ok" if live else None
    results = []
    for case in CASES:
        case_started = time.time()
        try:
            result = run_case(case, live=live, ollama_available=ollama_available)
            errors = evaluate(case, result)
        except Exception as error:
            result = {"status": "error", "response": str(error)}
            errors = [str(error)]
        optional_skipped = (
            not errors
            and result.get("status") == "skipped"
            and case.expected.get("allow_skipped")
            and case.expected.get("status", "ok") != "skipped"
        )
        results.append(
            {
                "profile_id": case.profile_id,
                "nationality": case.nationality,
                "age": case.age,
                "gender": case.gender,
                "psychology": case.psychology,
                "question": case.question,
                "mechanic": case.mechanic,
                "integration": case.integration,
                "status": "skipped" if optional_skipped else "passed" if not errors else "failed",
                "errors": errors,
                "result": {
                    "status": result.get("status"),
                    "solver": result.get("solver"),
                    "response": result.get("response", ""),
                },
                "details": {
                    "duration_s": round(time.time() - case_started, 3),
                    "attachments": result.get("attachments", []),
                    "schema_valid": result.get("schema_valid"),
                    "memory_id": result.get("memory_id"),
                    "memory_passed": result.get("memory_passed"),
                    "markdown_table": result.get("markdown_table"),
                    "markdown_errors": result.get("markdown_errors", []),
                    "skip_reason": (
                        result.get("error") or result.get("response")
                    ) if result.get("status") == "skipped" else None,
                    "priors": result.get("priors"),
                    "graph_sources": result.get("graph_sources"),
                    "validation": result.get("validation"),
                    "plan": result.get("plan"),
                    "action": result.get("action"),
                    "error": result.get("error"),
                },
            }
        )
    integration = [result for result in results if result["integration"]]
    general = [result for result in results if not result["integration"]]
    passed = sum(result["status"] == "passed" for result in results)
    skipped = sum(result["status"] == "skipped" for result in results)
    failed = sum(result["status"] == "failed" for result in results)
    evaluated = passed + failed
    return {
        "mode": "live" if live else "mock",
        "backend": "real" if live else "mock",
        "health": health,
        "profiles_fictifs": True,
        "total": len(results),
        "integration_total": len(integration),
        "general_total": len(general),
        "passed": passed,
        "skipped": skipped,
        "failed": failed,
        "integration_passed": sum(result["status"] == "passed" for result in integration),
        "general_passed": sum(result["status"] == "passed" for result in general),
        "integration_skipped": sum(result["status"] == "skipped" for result in integration),
        "general_skipped": sum(result["status"] == "skipped" for result in general),
        "success_rate": round(100 * passed / evaluated, 1) if evaluated else 0.0,
        "elapsed_s": round(time.time() - started, 3),
        "results": results,
    }


def write_reports(report):
    json_path = ROOT / "profile_report.json"
    text_path = ROOT / "profile_report.txt"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    health = report.get("health", {})
    title = "RAPPORT DE TEST RÉEL HARMONIE — 50 CAS" if report["mode"] == "live" else "RAPPORT DE SIMULATION DES 50 PROFILS HARMONIE"
    lines = [
        title,
        f"Backend: {report.get('backend', report['mode'])} | Ollama: {health.get('status', 'inconnu')} | Modèles: {health.get('models', '?')}",
        f"Total: {report['total']} | Réussis: {report['passed']} | Ignorés: {report.get('skipped', 0)} | Échecs: {report['failed']} | Réussite: {report['success_rate']}% (cas evalués)",
        f"Intégration: {report['integration_passed']}/{report['integration_total']} | Général: {report['general_passed']}/{report['general_total']}",
        f"Temps total: {report['elapsed_s']}s",
        "",
    ]
    for result in report["results"]:
        details = result.get("details", {})
        lines.append(
            f"{result['profile_id']} | {result['nationality']} | {result['age']} ans | {result['gender']} | "
            f"{result['psychology']} | {result['mechanic']} | {result['status'].upper()}"
        )
        lines.append(f"  Question: {result['question']}")
        lines.append(
            f"  Durée: {details.get('duration_s')}s | Solver: {result['result'].get('solver')} | "
            f"Schema valid: {details.get('schema_valid')}"
        )
        if result["errors"]:
            lines.append(f"  Erreurs: {'; '.join(result['errors'])}")
        if result["status"] == "skipped":
            lines.append(f"  Ignoré (service optionnel): {details.get('skip_reason') or 'cause non précisée'}")
        if details.get("markdown_errors"):
            lines.append(f"  Tableau: {'; '.join(details['markdown_errors'])}")
        if details.get("priors"):
            lines.append(f"  Priors: {json.dumps(details['priors'], ensure_ascii=False)}")
        if details.get("graph_sources"):
            lines.append(f"  Sources GraphRAG: {details['graph_sources']}")
        if details.get("attachments"):
            lines.append(f"  Pièces jointes: {json.dumps(details['attachments'], ensure_ascii=False)}")
        if details.get("validation"):
            lines.append(f"  Validation: {json.dumps(details['validation'], ensure_ascii=False)}")
        if details.get("plan"):
            lines.append(f"  Plan: {json.dumps(details['plan'], ensure_ascii=False)}")
        lines.append(f"  Réponse: {result['result']['response']}")
        lines.append("")
    text_path.write_text("\n".join(lines), encoding="utf-8")
    command = open_report_in_notepad(text_path)
    print(f"Rapport texte: {text_path}")
    print(f"Rapport JSON: {json_path}")
    print(f"Bloc-notes PowerShell: {command}")
    return text_path, json_path


if __name__ == "__main__":
    simulation = run_simulation(live="--live" in sys.argv)
    write_reports(simulation)
    print(
        f"Simulation {simulation['mode']}: {simulation['passed']} réussis | {simulation.get('skipped', 0)} ignorés | "
        f"{simulation['failed']} échecs | intégration {simulation['integration_passed']}/{simulation['integration_total']}"
    )
    if simulation["failed"]:
        raise SystemExit(1)
