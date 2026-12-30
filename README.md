# Harmonie — Assistant IA local

Harmonie est un assistant IA de bureau en français, construit avec Python et Pygame. Il combine une interface sombre ou claire, une reconnaissance vocale, une synthèse vocale et un backend Ollama local.

## Fonctionnalités

- Interface avec deux thèmes et zone de saisie responsive.
- Moteurs locaux pour les mathématiques, la logique, l’environnement et les traductions courantes.
- Routeur central pour choisir entre traitement local, modèle rapide ou modèle complexe.
- Génération de code Python avec sauvegarde dans `data/generated_code/`.
- Transcription vocale avec FasterWhisper et synthèse avec pyttsx3.
- Cache Ollama compressé avec expiration et métriques de tokens.
- Benchmark de fiabilité avec cas automatiques et cas manuels.

## Architecture

```text
Interface Pygame
    ↓
Orchestrator
    ├── Moteurs locaux
    ├── Générateur de code
    └── Client Ollama
            ├── llama3.2:1b
            └── qwen3.5:4b avec repli
```

## Installation

```bash
pip install pygame pillow httpx pyttsx3 pyaudio faster-whisper
```

Ollama doit être installé et démarré séparément avec les modèles souhaités.

## Lancement

```bash
python harmonie_app.py
```

## Tests

```bash
python tests/test_core_optimizations.py
python tests/test_orchestrator.py
python tests/test_ui_layout.py
python tests/test_reliability.py
```

Le benchmark de fiabilité écrit `reliability_report.txt` et `reliability_report.json` à la racine du projet.
