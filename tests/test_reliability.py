"""Benchmark de fiabilité Harmonie avec réponses attendues et rapport."""
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_connectors.ollama_client import generate, generate_complex, healthcheck, close as close_ollama
from harmonie_core.code_generator import generate_code, is_code_request
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.reliability import evaluate_response

TARGET_RELIABILITY = 100.0


def make_case(category, question, any_of=None, all_of=None, forbidden=None, manual=False):
    return {
        "category": category,
        "question": question,
        "any_of": any_of or [],
        "all_of": all_of or [],
        "forbidden": forbidden or [],
        "manual": manual,
    }


CASES = [
    make_case("math", "Résolue l'équation : 2x + 5 = 15", any_of=["x = 5"]),
    make_case("math", "x + 2 = 5", any_of=["x = 3"]),
    make_case("math", "Calcule 2 + 3 * 4", any_of=["= 14"]),
    make_case("math", "Calcule 10 / 2", any_of=["= 5"]),
    make_case("math", "Quel est le prochain nombre : 2, 4, 8, 16, ?", any_of=["32"]),
    make_case("math", "Quel est le prochain nombre : 1, 3, 5, 7, ?", any_of=["9"]),
    make_case("math", "Combien de secondes dans une heure ?", any_of=["3600"]),
    make_case("math", "Combien de minutes dans une heure ?", any_of=["60"]),
    make_case(
        "logic",
        "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?",
        any_of=["oui", "mammifere"],
        forbidden=["non"],
    ),
    make_case(
        "logic",
        "Si tous les humains sont mortels et Socrate est humain, Socrate est-il mortel ?",
        any_of=["oui", "mortel"],
        forbidden=["non"],
    ),
    make_case("culture", "Quelle est la capitale du Japon ?", any_of=["tokyo"]),
    make_case("culture", "Qui a écrit Les Misérables ?", any_of=["victor hugo", "hugo"]),
    make_case("culture", "Quelle est la capitale de la France ?", any_of=["paris"]),
    make_case("culture", "Qui a écrit Roméo et Juliette ?", any_of=["shakespeare"]),
    make_case("tech", "Explique ce qu'est une API REST.", manual=True),
    make_case(
        "tech",
        "Quelle est la différence entre Python et JavaScript ?",
        manual=True,
    ),
    make_case("tech", "Qu'est-ce qu'un container Docker ?", manual=True),
    make_case(
        "tech",
        "Génère du code Python pour additionner deux nombres",
        manual=True,
    ),
    make_case("science", "Pourquoi le ciel est-il bleu ?", manual=True),
    make_case("science", "Qu'est-ce que la gravitation ?", manual=True),
    make_case("science", "Explique la théorie de l'évolution.", manual=True),
    make_case("langue", "Traduis 'bonjour' en japonais.", any_of=["konnichiwa"]),
    make_case("langue", "Comment dit-on 'merci' en espagnol ?", any_of=["gracias"]),
    make_case("langue", "Traduis 'chat' en arabe.", any_of=["قطة"]),
    make_case(
        "env",
        "Quels outils as-tu à ta disposition ?",
        any_of=["maths", "code", "voix"],
        forbidden=["google", "japon"],
    ),
    make_case(
        "env",
        "Dans quel pays te trouves-tu ?",
        any_of=["je ne sais pas", "ne sais pas", "inconnu"],
        forbidden=["google", "japon", "france"],
    ),
    make_case("philo", "Qu'est-ce que la liberté ?", manual=True),
    make_case("philo", "Peux-tu être consciente d'exister ?", manual=True),
    make_case("crea", "Raconte-moi une blague.", manual=True),
    make_case("crea", "Écris un petit poème sur l'amour.", manual=True),
]


def answer_question(
    question,
    reasoning,
    math_engine,
    logic_engine,
    environment_engine,
    translation_engine,
    context,
    ollama_available,
):
    if is_code_request(question):
        if not ollama_available:
            return {"status": "skipped", "response": "", "solver": "code", "total_tokens": None}
        result = generate_code(question)
        return {
            "status": result["status"],
            "response": result.get("code", result.get("error", "")),
            "solver": "code",
            "total_tokens": result.get("total_tokens"),
        }

    local_results = [
        math_engine.solve(question),
        logic_engine.solve(question),
        environment_engine.solve(question, context),
        translation_engine.solve(question),
    ]
    local_result = next((result for result in local_results if result is not None), None)
    if local_result is not None:
        return {
            "status": "ok",
            "response": local_result["response"],
            "solver": local_result.get("method", "local"),
            "total_tokens": 0,
        }

    if not ollama_available:
        return {"status": "skipped", "response": "", "solver": "ollama", "total_tokens": None}
    environment = (
        f"OS={context.get('os')}; Ollama={'ok' if ollama_available else 'indisponible'}; "
        "outils=maths,code,voix"
    )
    prompt = reasoning.get_enhanced_prompt(question, environment=environment)
    generate_func = generate_complex if reasoning.requires_complex_model(question) else generate
    result = generate_func(
        prompt,
        system=reasoning.system_prompt,
        max_tokens=reasoning.get_token_budget(question),
    )
    return {
        "status": result["status"],
        "response": result.get("response", result.get("error", "")),
        "solver": "ollama",
        "total_tokens": result.get("total_tokens"),
    }


def run_reliability_test():
    health = healthcheck()
    ollama_available = health["status"] == "ok"
    context = {
        "os": platform.system(),
        "ollama": ollama_available,
        "tools": ["maths", "code", "voix"],
        "country": None,
    }
    reasoning = ReasoningEngine()
    math_engine = MathEngine()
    logic_engine = LogicEngine()
    environment_engine = EnvironmentEngine()
    translation_engine = TranslationEngine()
    results = []

    print(f"Benchmark de fiabilité : {len(CASES)} cas | Ollama: {health['status']}")
    for index, case in enumerate(CASES, 1):
        started = time.time()
        answer = answer_question(
            case["question"],
            reasoning,
            math_engine,
            logic_engine,
            environment_engine,
            translation_engine,
            context,
            ollama_available,
        )
        skipped = answer["status"] == "skipped"
        correct = None if skipped else evaluate_response(case, answer["response"], answer["status"])
        result = {
            **case,
            "num": index,
            "response": answer["response"],
            "status": answer["status"],
            "solver": answer["solver"],
            "correct": correct,
            "skipped": skipped,
            "elapsed_s": round(time.time() - started, 2),
            "total_tokens": answer.get("total_tokens"),
        }
        results.append(result)
        if skipped:
            label = "IGNORÉ"
        else:
            label = "OK" if correct is True else "MANUEL" if correct is None else "ERREUR"
        print(f"[{index}/{len(CASES)}] {label} | {case['category']} | {case['question'][:60]}")

    automatic = [
        result for result in results
        if not result.get("skipped") and result["correct"] is not None
    ]
    correct_count = sum(1 for result in automatic if result["correct"] is True)
    reliability = 100 * correct_count / len(automatic) if automatic else 0.0
    manual_pending = sum(
        1 for result in results
        if not result.get("skipped") and result["correct"] is None
    )
    skipped_count = sum(1 for result in results if result.get("skipped"))

    categories = {}
    for result in results:
        category = result["category"]
        stats = categories.setdefault(
            category,
            {"total": 0, "automatic": 0, "correct": 0, "manual_pending": 0, "skipped": 0},
        )
        stats["total"] += 1
        if result.get("skipped"):
            stats["skipped"] += 1
            continue
        if result["correct"] is True:
            stats["correct"] += 1
        elif result["correct"] is None:
            stats["manual_pending"] += 1
        if result["correct"] is not None:
            stats["automatic"] += 1
    for stats in categories.values():
        stats["reliability_percent"] = (
            round(100 * stats["correct"] / stats["automatic"], 1) if stats["automatic"] else None
        )

    report_data = {
        "date": datetime.now().isoformat(),
        "health": health,
        "summary": {
            "total_cases": len(results),
            "automatic_cases": len(automatic),
            "correct": correct_count,
            "reliability_percent": round(reliability, 1),
            "target_percent": TARGET_RELIABILITY,
            "manual_pending": manual_pending,
            "skipped": skipped_count,
            "ollama_available": ollama_available,
        },
        "categories": categories,
        "results": results,
    }
    json_report = ROOT / "reliability_report.json"
    text_report = ROOT / "reliability_report.txt"
    json_report.write_text(json.dumps(report_data, indent=2, ensure_ascii=False), encoding="utf-8")

    with text_report.open("w", encoding="utf-8") as file:
        file.write("RAPPORT DE FIABILITE HARMONIE\n")
        file.write(f"Ollama: {health['status']}\n")
        file.write("Le score automatique couvre uniquement les cas objectivement vérifiables.\n")
        file.write(f"Fiabilité automatique: {reliability:.1f}% ({correct_count}/{len(automatic)})\n")
        file.write(f"Objectif: {TARGET_RELIABILITY:.1f}% | Manuels en attente: {manual_pending} | Ignorés: {skipped_count}\n\n")
        for category, stats in sorted(categories.items()):
            file.write(f"{category}: {stats}\n")
        file.write("\nDÉTAIL\n")
        for result in results:
            if result.get("skipped"):
                label = "IGNORÉ"
            else:
                label = "OK" if result["correct"] is True else "MANUEL" if result["correct"] is None else "ERREUR"
            file.write(f"[{label}] {result['category']} | {result['question']}\n")
            file.write(f"  Réponse: {result['response'][:300]}\n")
            file.write(f"  Solver: {result['solver']} | Temps: {result['elapsed_s']}s\n\n")

    print("=" * 60)
    print(f"Fiabilité automatique: {reliability:.1f}% ({correct_count}/{len(automatic)})")
    print(f"Objectif: {TARGET_RELIABILITY:.1f}% | Manuels en attente: {manual_pending} | Ignorés: {skipped_count}")
    if skipped_count:
        print("⚠️ Des cas ont été ignorés : la fiabilité globale n'est pas validée.")
    print(f"Rapport: {text_report}")
    print(f"JSON: {json_report}")
    close_ollama()
    return report_data


if __name__ == "__main__":
    run_reliability_test()
