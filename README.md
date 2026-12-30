# Harmonie - Interface Mystical Fantasy

Interface RPG Fantasy pour l'assistant IA Harmonie, construite avec Pygame.

## 🎨 Fonctionnalités

- **Thème Mystical Fantasy** complet avec palette de couleurs arcaniques
- **Bordures ornées** avec motifs géométriques et losanges aux coins
- **Médaillons circulaires** pour le logo, avatars et icônes
- **Barres de ressources** animées (Mana, Énergie)
- **Boutons thématisés** fantasy avec effets de survol
- **Fond étoilé animé** avec scintillement
- **Bulles de chat** avec queues et avatars
- **Micro interactif** avec état actif/inactif

## 📦 Installation

```bash
pip install pygame pillow
```

## 🚀 Lancement

```bash
# Tester les composants
python test_interface.py

# Lancer l'interface complète
python harmonie_app.py
```

## 🎮 Contrôles

- **Clic** sur les boutons de navigation
- **Clic** dans la zone de texte pour écrire
- **Entrée** pour envoyer un message
- **Clic** sur le micro pour activer/désactiver
- **Échap** pour désactiver la saisie

## 🏗️ Structure du projet

```
├── harmonie_app.py      # Application principale
├── test_interface.py    # Tests des composants
├── ui/
│   └── mystical_theme.py # Thème et primitives de dessin
└── .gitignore
```

## 🎨 Palette de couleurs

| Élément | Couleur |
|---------|---------|
| Fond profond | `#0A0519` |
| Cristal bleu | `#64B4FF` |
| Or mystique | `#FFD764` |
| Violet arcanique | `#B464FF` |
| Texte principal | `#F0F0FF` |

## ✨ Prochaines étapes

- [ ] Intégration avec le backend Ollama
- [ ] Reconnaissance vocale (STT)
- [ ] Synthèse vocale (TTS)
- [ ] Animations de particules magiques
- [ ] Sons d'ambiance fantasy
- [ ] Sauvegarde des conversations
