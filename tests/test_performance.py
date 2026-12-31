"""
Harmonie - Test de performance rapide
Mesure la latence envoi/réception avec plusieurs requêtes
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.reasoning_engine import ReasoningEngine


def test_latency():
    print("=" * 60)
    print("  TEST LATENCE HARMONIE")
    print("=" * 60)
    
    health = healthcheck()
    print(f"Ollama: {health['status']} | Modèles: {health.get('models', '?')}\n")
    
    if health["status"] != "ok":
        print("❌ Ollama non disponible")
        return
    
    engine = ReasoningEngine()
    
    # Tests de latence séquentielle
    questions = [
        "Bonjour !",
        "Quelle heure est-il ?",
        "Explique la gravité en une phrase.",
        "Raconte une blague courte.",
        "Traduis 'merci' en anglais.",
    ]
    
    print("LATENCE SÉQUENTIELLE:")
    print("-" * 60)
    
    times = []
    for i, q in enumerate(questions, 1):
        prompt = engine.get_enhanced_prompt(q)
        t0 = time.time()
        result = generate(
            prompt,
            system=engine.system_prompt,
            max_tokens=engine.get_token_budget(q),
        )
        elapsed = time.time() - t0
        times.append(elapsed)
        
        status = "✅" if result["status"] == "ok" else "❌"
        reply = result.get("response", "")[:40]
        print(f"  [{i}] {status} {elapsed:.2f}s | {q[:30]}... → {reply}...")
    
    avg = sum(times) / len(times)
    min_t = min(times)
    max_t = max(times)
    
    print(f"\n  Moyenne: {avg:.2f}s | Min: {min_t:.2f}s | Max: {max_t:.2f}s")
    
    # Test de concurrence (3 requêtes simultanées)
    print("\nCONCURRENCE (3 requêtes simultanées):")
    print("-" * 60)
    
    import threading
    
    results = []
    
    def ask(q, idx):
        prompt = engine.get_enhanced_prompt(q)
        t0 = time.time()
        result = generate(
            prompt,
            system=engine.system_prompt,
            max_tokens=engine.get_token_budget(q),
        )
        elapsed = time.time() - t0
        results.append((idx, elapsed, result["status"]))
    
    threads = []
    for i, q in enumerate(questions[:3]):
        t = threading.Thread(target=ask, args=(q, i))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    conc_times = [r[1] for r in results]
    conc_avg = sum(conc_times) / len(conc_times) if conc_times else 0
    conc_ok = sum(1 for r in results if r[2] == "ok")
    
    print(f"  Requêtes: 3 | OK: {conc_ok} | Moyenne: {conc_avg:.2f}s")
    
    # Résumé
    print("\n" + "=" * 60)
    print("  RÉSUMÉ PERFORMANCE")
    print("=" * 60)
    print(f"  Latence séquentielle: {avg:.2f}s moyenne")
    print(f"  Latence concurrente:  {conc_avg:.2f}s moyenne")
    print(f"  Taux de succès:       {conc_ok}/3")
    print("=" * 60)
    
    close_ollama()


if __name__ == "__main__":
    test_latency()
