"""
Harmonie - Gestion des paramètres utilisateur
Sauvegarde des préférences (voix, thème, taille fenêtre)
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"

# Paramètres par défaut
DEFAULT_SETTINGS = {
    "voice_profile": "chaleureuse",
    "gem_theme": "amethyst",
    "nebula_theme": "violet",
    "window_width": 1200,
    "window_height": 800,
    "tts_enabled": True,
    "stt_enabled": True,
}


class SettingsManager:
    """Gère la sauvegarde et la récupération des paramètres"""
    
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.settings = self._load()
    
    def _load(self) -> dict:
        """Charge les paramètres"""
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    # Fusion avec les valeurs par défaut
                    return {**DEFAULT_SETTINGS, **saved}
            except Exception as e:
                print(f"Erreur chargement settings: {e}")
        return DEFAULT_SETTINGS.copy()
    
    def _save(self):
        """Sauvegarde les paramètres"""
        try:
            with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erreur sauvegarde settings: {e}")
    
    def get(self, key: str, default=None):
        """Récupère un paramètre"""
        return self.settings.get(key, default)
    
    def set(self, key: str, value):
        """Définit un paramètre"""
        self.settings[key] = value
        self._save()
    
    def get_all(self) -> dict:
        """Retourne tous les paramètres"""
        return self.settings.copy()
    
    def reset(self):
        """Remet les paramètres par défaut"""
        self.settings = DEFAULT_SETTINGS.copy()
        self._save()


if __name__ == "__main__":
    mgr = SettingsManager()
    print("Paramètres:", mgr.get_all())
    mgr.set("voice_profile", "mystique")
    print("Après modification:", mgr.get_all())
