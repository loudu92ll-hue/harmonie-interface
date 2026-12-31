# Harmonie - Assistant IA local (interface Mystical Fantasy)

Assistant IA de bureau en **Python + Pygame**, connecté à **Ollama** en local, avec mémoire de conversation, voix (TTS/STT) et deux thèmes visuels.

## ✨ Fonctionnalités

- **Chat avec mémoire** : Harmonie se souvient des derniers échanges de la conversation (historique envoyé au modèle via l'API `/api/chat` d'Ollama)
- **Conversations persistantes** : sauvegarde JSON, panneau Historique pour recharger une ancienne conversation ou en démarrer une nouvelle
- **Indicateur "réfléchit..."** : animation pendant la génération, réponse appliquée de façon thread-safe via les événements Pygame
- **Deux thèmes** : A "Verre Dépoli & Métal Brossé" (dégradé radial en cache) et B "Carbone Mat & Néon Subtil" (obsidienne + micro-grille), commutables
- **Panneau Paramètres** : thème, profil de voix, synthèse vocale on/off
- **Panneau Système** : état d'Ollama, modèles disponibles, dernière latence, statistiques
- **Génération de code** : détection des demandes de code, génération via Ollama, sauvegarde dans `data/generated_code/`
- **Moteur de raisonnement** : adaptation du prompt selon le contexte détecté (maths, logique, tech, philo, éthique, créatif)
- **Voix** : TTS (pyttsx3, 4 profils) et STT (faster-whisper + PyAudio, français)

## 📦 Installation

```bash
pip install -r requirements.txt
```

Dépendances optionnelles (voix) : `pyaudio` et `faster-whisper` pour la reconnaissance vocale, `pyttsx3` pour la synthèse.

## 🚀 Lancement

```bash
# Lancer l'interface complète (Ollama doit tourner en local)
python harmonie_app.py

# Tester le client Ollama (avec test de mémoire)
python harmonie_connectors/ollama_client.py

# Tests de capacités et de performance (Ollama requis)
python tests/test_capabilities.py
python tests/test_performance.py
```

## 🎮 Contrôles

- **Clic** sur la sidebar : Agents (chat), Historique, Paramètres, Système
- **Clic** dans la zone de texte pour écrire, **Entrée** ou bouton **Valider** pour envoyer
- **Nouvelle conv.** : démarrer une nouvelle conversation
- **Micro** : enregistrer une question vocale (10 s max, arrêt auto)
- **Molette / scrollbar** : faire défiler le chat
- **Échap** : désactiver la saisie

## 🏗️ Structure du projet

```
├── harmonie_app.py                 # Application principale (UI + orchestration)
├── requirements.txt                # Dépendances Python
├── ui/
│   ├── mystical_theme.py           # Thèmes A/B, polices, primitives de dessin
│   └── icons.py                    # Icônes PNG générées avec PIL
├── harmonie_connectors/
│   └── ollama_client.py            # Client Ollama (generate + chat avec mémoire)
├── harmonie_core/
│   ├── reasoning_engine.py         # Détection de contexte et prompts système
│   ├── code_generator.py           # Génération de code Python à la demande
│   ├── conversation_manager.py     # Conversations persistantes (JSON)
│   ├── settings_manager.py         # Préférences utilisateur (JSON)
│   ├── speech_to_text.py           # Reconnaissance vocale (Whisper)
│   └── voice_modulator.py          # Synthèse vocale avec profils et personnalité
└── tests/
    ├── test_capabilities.py        # 25 questions sur 9 catégories + rapport
    └── test_performance.py         # Latence séquentielle et concurrence
```

## ⚙️ Configuration

- **Modèle Ollama** : `llama3.2:1b` par défaut (voir `DEFAULT_MODEL` dans `harmonie_connectors/ollama_client.py`)
- **Mémoire** : `HISTORY_DEPTH` dans `harmonie_app.py` (nombre de messages passés envoyés au modèle, 12 par défaut)
- **Voix** : profil et TTS modifiables dans le panneau Paramètres
- **Thème** : bouton en haut à droite ou panneau Paramètres

## ✨ Prochaines étapes

- [ ] Streaming des réponses token par token
- [ ] Sélecteur de modèle Ollama dans le panneau Système
- [ ] Design fantasy complet (couronne, galaxie multi-couches) — voir issue #11
- [ ] RAG simple sur documents locaux
- [ ] Sons d'ambiance fantasy
