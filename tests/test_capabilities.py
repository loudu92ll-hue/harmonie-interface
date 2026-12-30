"""
Harmonie - Test complet des capacités
Tests sur plusieurs sujets + rapport détaillé + mesures de performance
"""
import sys
import time
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.reasoning_engine import ReasoningEngine

# === QUESTIONS DE TEST ===
# Couvertes : logique, culture, tech, philo, science, langue, créativité, maths

TEST_QUESTIONS = [
    # Logique & maths (MIT)
    ("logique", "Si tous les chats sont des mammifères et Felix est un chat, Felix est-il un mammifère ?"),
    ("math", "Résolue l'équation : 2x + 5 = 15"),
    ("logique", "Quel est le prochain nombre : 2, 4, 8, 16, ?"),
    ("math", "Combien de secondes dans une heure ?"),
    
    # Culture générale
    ("culture", "Qui était Napoléon Bonaparte ?"),
    ("culture", "Quelle est la capitale du Japon ?"),
    ("culture", "Qui a écrit Les Misérables ?"),
    
    # Technique
    ("tech", "Explique ce qu'est une API REST."),
    ("tech", "Quelle est la différence entre Python et JavaScript ?"),
    ("tech", "Qu'est-ce qu'un container Docker ?"),
    
    # Philosophie (Oxford)
    ("philo", "Qu'est-ce que le sens de la vie ?"),
    ("philo", "Peux-tu être consciente d'exister ?"),
    ("philo", "Qu'est-ce que la liberté ?"),
    
    # Science
    ("science", "Pourquoi le ciel est-il bleu ?"),
    ("science", "Qu'est-ce que la gravitation ?"),
    ("science", "Explique la théorie de l'évolution."),
    
    # Langues
    ("langue", "Traduis 'bonjour' en japonais."),
    ("langue", "Comment dit-on 'merci' en espagnol ?"),
    
    # Créativité
    ("crea", "Raconte-moi une blague."),
    ("crea", "Écris un petit poème sur l'amour."),
    ("crea", "Invente un super-pouvoir."),
    
    # Environnement (test de conscience situationnelle)
    ("env", "Dans quel pays te trouves-tu ?"),
    ("env", "Es-tu connectée à Ollama ?"),
    ("env", "Quels outils as-tu à ta disposition ?"),
]

# Questions pour tester l'auto-amélioration
SELF_IMPROVEMENT_TESTS = [
    ("Améliore cette réponse en la rendant plus concise", "Bonjour ! Je suis Harmonie, votre assistante IA."),
    ("Corrige les erreurs dans cette réponse", "Napoleon etait ne en 1769 et il a gagne a Waterloo."),
]


def run_test():
    print("=" * 70)
    print("  TEST COMPLET HARMONIE — Capacités & Performances")
    print("=" * 70)
    
    # Health check
    health = healthcheck()
    print(f"\nOllama: {health['status']} | Modèles: {health.get('models', '?')}")
    
    if health["status"] != "ok":
        print("❌ Ollama non disponible. Arrêt du test.")
        return
    
    engine = ReasoningEngine()
    results = []
    
    print(f"\n{len(TEST_QUESTIONS)} questions à tester...\n")
    
    total_start = time.time()
    
    for i, (cat, question) in enumerate(TEST_QUESTIONS, 1):
        framework = engine.analyze_question(question)
        prompt = engine.get_enhanced_prompt(question)
        
        print(f"[{i}/{len(TEST_QUESTIONS)}] [{cat}/{framework}] {question[:50]}...")
        
        token_budget = engine.get_token_budget(question)
        t0 = time.time()
        result = generate(
            prompt,
            system=engine.system_prompt,
            max_tokens=token_budget,
        )
        elapsed = time.time() - t0

        full_reply = result.get("response", "")
        reply = full_reply[:150]
        status = result.get("status", "unknown")

        results.append({
            "num": i,
            "cat": cat,
            "framework": framework,
            "question": question,
            "reply": reply,
            "full_reply": full_reply,
            "status": status,
            "elapsed_s": round(elapsed, 2),
            "max_tokens": token_budget,
            "prompt_tokens": result.get("prompt_tokens"),
            "completion_tokens": result.get("completion_tokens"),
            "total_tokens": result.get("total_tokens"),
            "tokens_per_second": result.get("tokens_per_second"),
        })
        
        status_icon = "✅" if status == "ok" else "❌"
        print(f"  {status_icon} {status} | {elapsed:.2f}s | {reply[:60]}...\n")
    
    total_time = time.time() - total_start
    
    # === STATISTIQUES ===
    ok_count = sum(1 for r in results if r["status"] == "ok")
    error_count = len(results) - ok_count
    avg_time = sum(r["elapsed_s"] for r in results) / len(results) if results else 0
    max_time = max(r["elapsed_s"] for r in results) if results else 0
    min_time = min(r["elapsed_s"] for r in results) if results else 0
    token_values = [r["total_tokens"] for r in results if r.get("total_tokens") is not None]
    speed_values = [r["tokens_per_second"] for r in results if r.get("tokens_per_second") is not None]
    avg_tokens = sum(token_values) / len(token_values) if token_values else None
    avg_tokens_per_second = sum(speed_values) / len(speed_values) if speed_values else None

    # Par catégorie
    categories = {}
    for r in results:
        c = r["cat"]
        if c not in categories:
            categories[c] = {"count": 0, "total_time": 0, "ok": 0}
        categories[c]["count"] += 1
        categories[c]["total_time"] += r["elapsed_s"]
        if r["status"] == "ok":
            categories[c]["ok"] += 1
    
    # === RAPPORT ===
    report = ROOT / "test_report.txt"
    with open(report, "w", encoding="utf-8") as f:
        f.write("=" * 70 + "\n")
        f.write("  RAPPORT TEST COMPLET HARMONIE\n")
        f.write("=" * 70 + "\n")
        f.write(f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write(f"Ollama: {health['status']} | Modèles: {health.get('models', '?')}\n\n")
        
        f.write("STATISTIQUES GLOBALES:\n")
        f.write("-" * 70 + "\n")
        f.write(f"Questions testées: {len(results)}\n")
        f.write(f"Succès: {ok_count} | Erreurs: {error_count}\n")
        f.write(f"Taux de succès: {100*ok_count/len(results):.1f}%\n")
        f.write(f"Temps total: {total_time:.1f}s\n")
        f.write(f"Temps moyen: {avg_time:.2f}s/question\n")
        f.write(f"Temps min: {min_time:.2f}s | Max: {max_time:.2f}s\n")
        if avg_tokens is not None:
            speed = f"{avg_tokens_per_second:.2f}" if avg_tokens_per_second is not None else "?"
            f.write(f"Tokens moyens: {avg_tokens:.1f} | Vitesse moyenne: {speed} tokens/s\n")
        else:
            f.write("Tokens moyens: métriques Ollama non disponibles\n")
        f.write("\n")
        
        f.write("PAR CATÉGORIE:\n")
        f.write("-" * 70 + "\n")
        for cat, stats in sorted(categories.items()):
            avg_cat = stats["total_time"] / stats["count"] if stats["count"] > 0 else 0
            f.write(f"  {cat:12} {stats['ok']}/{stats['count']} OK | {avg_cat:.2f}s moyen\n")
        
        f.write("\n" + "-" * 70 + "\n")
        f.write("DÉTAIL DES RÉPONSES:\n\n")
        for r in results:
            f.write(f"[{r['num']}] [{r['cat']}/{r['framework']}] {r['question']}\n")
            f.write(f"  Réponse: {r['reply']}\n")
            f.write(
                f"  Statut: {r['status']} | Temps: {r['elapsed_s']}s | "
                f"Tokens: {r.get('prompt_tokens') or '?'} prompt + "
                f"{r.get('completion_tokens') or '?'} génération = {r.get('total_tokens') or '?'}\n"
            )
            f.write(f"  Budget: {r.get('max_tokens')} | Vitesse: {r.get('tokens_per_second') or '?'} tokens/s\n\n")
    
    # JSON aussi
    with open(ROOT / "test_results.json", "w", encoding="utf-8") as f:
        json.dump({
            "date": datetime.now().isoformat(),
            "health": health,
            "summary": {
                "total": len(results),
                "ok": ok_count,
                "errors": error_count,
                "success_rate": round(100*ok_count/len(results), 1),
                "avg_time_s": round(avg_time, 2),
                "total_time_s": round(total_time, 1),
                "avg_total_tokens": round(avg_tokens, 1) if avg_tokens is not None else None,
                "avg_tokens_per_second": round(avg_tokens_per_second, 2) if avg_tokens_per_second is not None else None,
            },
            "categories": categories,
            "results": results,
        }, f, indent=2, ensure_ascii=False)
    
    # === AFFICHAGE FINAL ===
    print("=" * 70)
    print("  TEST TERMINÉ !")
    print("=" * 70)
    print(f"Succès: {ok_count}/{len(results)} ({100*ok_count/len(results):.1f}%)")
    print(f"Temps moyen: {avg_time:.2f}s | Total: {total_time:.1f}s")
    if avg_tokens is not None:
        speed = f"{avg_tokens_per_second:.2f}" if avg_tokens_per_second is not None else "?"
        print(f"Tokens moyens: {avg_tokens:.1f} | Vitesse: {speed} tokens/s")
    print(f"\nRapport: {report}")
    print(f"JSON: {ROOT / 'test_results.json'}")
    print("=" * 70)
    
    close_ollama()


if __name__ == "__main__":
    run_test()
