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
- Pipeline multimodal : perception d’image, GraphRAG local, ajustement des priors et plan d’actions validé par schéma strict avec adaptateur Outlines enfichable.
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
python tests/test_profiles.py
python tests/test_multimodal_reasoning.py
python tests/test_scenarios.py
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

## Simulation des 50 profils

La simulation utilise 50 profils fictifs avec nationalité, âge, genre et psychologie synthétiques. Elle contient 25 tests d’intégration et 25 questions générales, sans API payante :

```bash
python tests/profile_simulation.py
```

Sur Windows, le lanceur PowerShell est :

```powershell
powershell -File tests/run_profile_simulation.ps1
```

Pour utiliser Ollama et les services multimédias réellement configurés :

```powershell
powershell -File tests/run_profile_simulation.ps1 -Live
```

Les fichiers `profile_report.txt` et `profile_report.json` sont générés à la racine. Le rapport texte s’ouvre automatiquement dans Notepad sous Windows et sa commande PowerShell est affichée pour un copier-coller.

Pour comparer exactement les mêmes 50 cas avec le backend réel sur ton PC, avec Ollama démarré et Python fonctionnel :

```powershell
powershell -File tests/run_profile_simulation.ps1 -Live
```

Le rapport réel inclut l’état Ollama, les durées, les réponses complètes, les pièces jointes, les priors, les sources GraphRAG et la validation des plans. Il s’ouvre automatiquement dans Notepad à la fin du test.

## Réécriture de texte et correction de code

La suite séparée `tests/rewrite_suite.py` teste la création d’un texte, la correction grammaticale, l’enrichissement du vocabulaire et la réécriture de code avec une faute de syntaxe ou un défaut de calcul. Les textes sont soumis à relecture manuelle ; les corrections de code sont validées par analyse statique sans exécution du code généré. Une validation rejette les réponses hors sujet et utilise un repli local pour les corrections grammaticales ou synonymes simples. La mémoire vectorielle locale injecte deux exemples de styles et de vocabulaire dans les réécritures, transmet le mode d’écriture demandé et enregistre chaque nouvelle version pour les suivantes.

```bash
python tests/rewrite_suite.py
```

Sur Windows, avec Ollama démarré :

```powershell
powershell -File tests/run_rewrite_simulation.ps1 -Live
```

Le rapport `rewrite_report.txt` s’ouvre automatiquement dans Notepad sous Windows.

## Scénarios multimédias

La suite `tests/media_suite.py` couvre la génération d’une image, la recherche d’une image sur Internet, l’analyse d’une vidéo locale et la création d’un mini-montage. Les adaptateurs vidéo sont optionnels ; sans extracteur de frames, modèle de vision ou éditeur local, les cas sont explicitement ignorés avec leur cause au lieu d’être simulés.

```bash
python tests/media_suite.py
```

Sur Windows :

```powershell
powershell -File tests/run_media_simulation.ps1 -Live
```

Le rapport `media_report.txt` s’ouvre automatiquement dans Notepad sous Windows.

### Génération d’une image détaillée en 240 secondes maximum

Le script `tests/generate_detail_image.py` génère une scène détaillée : un vieillard marocain en djellaba blanche dans un désert sous un ciel étoilé. Le routeur hybride impose un budget de 240 secondes et utilise par défaut 16 steps en 512 × 512.

```powershell
powershell -File tests/run_detail_image.ps1
```

ComfyUI doit être démarré en loopback avec un checkpoint SD 1.5 compatible low-VRAM, par exemple avec l’option `--lowvram`. Place le checkpoint dans `ComfyUI/models/checkpoints` ; tu peux donner son nom ou son chemin complet, Harmonie n’envoie que le nom du fichier à ComfyUI. Les réglages par défaut sont 16 steps en 512 × 512 ; ils sont modifiables avec `HARMONIE_COMFY_STEPS`, `HARMONIE_COMFY_WIDTH` et `HARMONIE_COMFY_HEIGHT`. Pour autoriser Diffusers en backend supplémentaire : `$env:HARMONIE_ENABLE_DIFFUSERS="1"`. Le rapport `detail_image_report.txt` et l’image générée sont ouverts localement après succès.

## Scénario perception + logique

`tests/test_multimodal_reasoning.py` couvre un schéma technique, la récupération GraphRAG locale, l’ajustement des priors, la génération d’un plan JSON et sa validation. Le validateur Outlines est enfichable ; sans bibliothèque Outlines, le repli est le schéma strict local `action_plan.py`. Les tests du sandbox utilisent une perception et une génération factices ; un test réel nécessite un modèle de vision Ollama et un modèle de génération disponible.

## Scénarios advanced

La suite `tests/scenario_suite.py` couvre six situations : flux vidéo chaotique avec fps/jitter/mémoire, code architectural incohérent avec hallucinations, panne système avec plan de réparation sûr, débat éthique avec priors, trou de mémoire ciblé et résistance à la désinformation. Aucune réparation destructive n’est exécutée.

```bash
python tests/scenario_suite.py
```

Sous Windows :

```powershell
powershell -File tests/run_scenarios.ps1
```

Les rapports `scenario_report.txt` et `scenario_report.json` sont générés à la racine et le rapport texte s’ouvre dans Notepad sous Windows.
