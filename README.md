# Harmonie — Assistant IA local

Harmonie est un assistant IA de bureau en français, construit avec Python et Pygame. Il combine une interface sombre ou claire, une reconnaissance vocale, une synthèse vocale et un backend Ollama local.

## Fonctionnalités

- Interface avec deux thèmes, zone de saisie responsive et bulles arrondies.
- Moteurs locaux pour les mathématiques, la logique, l’environnement, les traductions et les connaissances culturelles.
- Routeur central avec contexte partagé de type blackboard, clarification en cas d’incertitude et contexte isolé par requête.
- Génération de code Python avec garde-fous statiques et sauvegarde dans `data/generated_code/`.
- Transcription vocale avec FasterWhisper et synthèse avec pyttsx3, avec repli si ces modules sont absents.
- Cache Ollama compressé, budgets de tokens, métriques et diffusion des fragments en streaming.
- Réponses Markdown structurées : titres, listes, code et tableaux.
- Mémoire vectorielle locale persistante basée sur des empreintes lexicales, sans service externe.
- Miniatures d’images et de vidéos dans l’historique, avec ouverture locale ou HTTP après clic.
- Adaptateurs optionnels pour ComfyUI local, Wikimedia Commons et l’analyse d’images avec Ollama.
- Benchmark de fiabilité et test de charge de 200 questions avec 50 workers simultanés.

## Architecture

```text
Interface Pygame + file d’événements UI
    ↓
Orchestrator + Blackboard isolé par requête
    ├── Moteurs locaux
    ├── Mémoire vectorielle locale
    ├── Médias : ComfyUI / Wikimedia / vision Ollama
    ├── Garde-fous du code généré
    └── Client Ollama avec streaming
            ├── llama3.2:1b
            └── qwen3.5:4b avec repli
```

## Installation

```bash
pip install pygame pillow httpx pyttsx3 pyaudio faster-whisper
```

Pour le suivi WebSocket optionnel de ComfyUI :

```bash
pip install websockets
```

Ollama doit être installé et démarré séparément avec les modèles souhaités. La génération d’images ComfyUI reste limitée à `127.0.0.1` ou `localhost` et nécessite `HARMONIE_COMFY_CHECKPOINT`. L’analyse d’images utilise `HARMONIE_VISION_MODEL`, avec `llava` comme valeur par défaut.

## Lancement

```bash
python harmonie_app.py
```

## Tests

```bash
python tests/test_core_optimizations.py
python tests/test_orchestrator.py
python tests/test_code_guard.py
python tests/test_ui_layout.py
python tests/test_extended.py
python tests/test_media_ui.py
python tests/test_stress.py
python tests/test_reliability.py
```

Le test de charge avec backend factice et son rapport :

```bash
python tests/test_stress.py --report
```

Le test réel sur une machine avec Ollama et les services multimédias configurés :

```bash
python tests/test_stress.py --live
```

Les rapports sont générés à la racine du projet. Sous Windows, ils s’ouvrent automatiquement dans le Bloc-notes ; la commande PowerShell équivalente est aussi affichée. Les tests multimédias réels dépendent des modèles et services locaux disponibles ; les tests du sandbox utilisent des doublures lorsque ces services sont absents.
