"""Benchmark des capacités Harmonie via l’orchestrateur central."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_connectors.ollama_client import healthcheck, close as close_ollama, cache_info, clear_cache
from harmonie_core.orchestrator import Orchestrator
from harmonie_core.reporting import open_report_in_notepad


TEST_QUESTIONS = [
    ("logique", "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?"),
    ("math", "Résolue l'équation : 2x + 5 = 15"),
    ("logique", "Quel est le prochain nombre : 2, 4, 8, 16, ?"),
    ("math", "Combien de secondes dans une heure ?"),
    ("culture", "Qui était Napoléon Bonaparte ?"),
    ("culture", "Quelle est la capitale du Japon ?"),
    ("culture", "Qui a écrit Les Misérables ?"),
    ("tech", "Explique ce qu'est une API REST."),
    ("tech", "Quelle est la différence entre Python et JavaScript ?"),
    ("tech", "Qu'est-ce qu'un container Docker ?"),
    ("philo", "Qu'est-ce que le sens de la vie ?"),
    ("philo", "Peux-tu être consciente d'exister ?"),
    ("philo", "Qu'est-ce que la liberté ?"),
    ("science", "Pourquoi le ciel est-il bleu ?"),
    ("science", "Qu'est-ce que la gravitation ?"),
    ("science", "Explique la théorie de l'évolution."),
    ("langue", "Traduis 'bonjour' en japonais."),
    ("langue", "Comment dit-on 'merci' en espagnol ?"),
    ("crea", "Raconte-moi une blague."),
    ("crea", "Écris un petit poème sur l'amour."),
    ("crea", "Invente un super-pouvoir."),
    ("env", "Dans quel pays te trouves-tu ?"),
    ("env", "Es-tu connectée à Ollama ?"),
    ("env", "Quels outils as-tu à ta disposition ?"),
]


def metric(value):
    return "?" if value is None else value


def run_test():
    print("=" * 70)
    print("  TEST COMPLET HARMONIE — Capacités & Performances")
    print("=" * 70)
    health = healthcheck()
    ollama_available = health["status"] == "ok"
    print(f"\nOllama: {health['status']} | Modèles: {health.get('models', '?')}")
    clear_cache()
    orchestrator = Orchestrator()
    context = {
        "os": "Test",
        "ollama": ollama_available,
        "tools": ["maths", "code", "voix", "images"],
        "country": None,
    }
    results = []
    total_start = time.time()
    for index, (category, question) in enumerate(TEST_QUESTIONS, 1):
        started = time.time()
        answer = orchestrator.answer(question, context=context, ollama_available=ollama_available)
        status = answer["status"]
        result = {
            "num": index,
            "cat": category,
            "question": question,
            "reply": answer.get("response", "")[:150],
            "full_reply": answer.get("response", ""),
            "status": status,
            "elapsed_s": round(time.time() - started, 2),
            "solver": answer.get("solver"),
            "total_tokens": answer.get("total_tokens"),
            "cache_hit": (answer.get("raw_result") or {}).get("cache_hit", False),
        }
        results.append(result)
        label = "IGNORÉ" if status == "skipped" else "OK" if status == "ok" else "ERREUR"
        print(f"[{index}/{len(TEST_QUESTIONS)}] {label} | {category} | {question[:60]}")

    total_time = time.time() - total_start
    ok_count = sum(result["status"] == "ok" for result in results)
    error_count = sum(result["status"] == "error" for result in results)
    skipped_count = sum(result["status"] == "skipped" for result in results)
    evaluated = ok_count + error_count
    success_rate = 100 * ok_count / evaluated if evaluated else 0.0
    average_time = sum(result["elapsed_s"] for result in results) / len(results)
    token_values = [result["total_tokens"] for result in results if result.get("total_tokens") is not None]
    average_tokens = sum(token_values) / len(token_values) if token_values else None
    categories = {}
    for result in results:
        stats = categories.setdefault(result["cat"], {"count": 0, "total_time": 0.0, "ok": 0, "skipped": 0})
        stats["count"] += 1
        stats["total_time"] += result["elapsed_s"]
        stats["ok"] += result["status"] == "ok"
        stats["skipped"] += result["status"] == "skipped"

    report = ROOT / "test_report.txt"
    report.write_text(
        "\n".join(
            [
                "RAPPORT TEST COMPLET HARMONIE",
                f"Date: {datetime.now().isoformat()}",
                f"Ollama: {health['status']} | Modèles: {health.get('models', '?')}",
                f"Questions: {len(results)} | OK: {ok_count} | Erreurs: {error_count} | Ignorés: {skipped_count}",
                f"Succès sur cas évalués: {success_rate:.1f}% | Temps total: {total_time:.1f}s",
                f"Temps moyen: {average_time:.2f}s | Tokens moyens: {metric(average_tokens)}",
                f"Cache Ollama: {cache_info()}",
                "",
                *[
                    f"{category}: {stats}"
                    for category, stats in sorted(categories.items())
                ],
                "",
                "DÉTAIL",
                *[
                    f"[{result['num']}] {result['status']} | {result['cat']} | {result['question']}\n"
                    f"  Réponse: {result['reply']}\n  Solver: {result['solver']} | Temps: {result['elapsed_s']}s"
                    for result in results
                ],
            ]
        ),
        encoding="utf-8",
    )
    json_report = ROOT / "test_results.json"
    json_report.write_text(
        json.dumps(
            {
                "date": datetime.now().isoformat(),
                "health": health,
                "summary": {
                    "total": len(results),
                    "ok": ok_count,
                    "errors": error_count,
                    "skipped": skipped_count,
                    "success_rate": round(success_rate, 1),
                    "avg_time_s": round(average_time, 2),
                    "total_time_s": round(total_time, 1),
                    "avg_total_tokens": round(average_tokens, 1) if average_tokens is not None else None,
                },
                "categories": categories,
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print("=" * 70)
    print(f"OK: {ok_count} | Erreurs: {error_count} | Ignorés: {skipped_count} | Réussite évaluée: {success_rate:.1f}%")
    print(f"Temps moyen: {average_time:.2f}s | Total: {total_time:.1f}s")
    print(f"Rapport: {report}")
    print(f"JSON: {json_report}")
    command = open_report_in_notepad(report)
    print(f"Bloc-notes PowerShell: {command}")
    print("=" * 70)
    close_ollama()
    return {"report": report, "json": json_report, "results": results}


if __name__ == "__main__":
    run_test()
