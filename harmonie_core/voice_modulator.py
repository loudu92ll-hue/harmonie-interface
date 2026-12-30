"""
Harmonie - Module de voix évolutive
TTS avec nuances, jeux, personnalité non-robotique
"""
try:
    import pyttsx3
except ImportError:
    pyttsx3 = None
import random
import re

# === PROFILS DE VOIX ===
VOICE_PROFILES = {
    "chaleureuse": {
        "rate": 175,
        "volume": 0.9,
        "description": "Voix chaleureuse et bienveillante"
    },
    "mystique": {
        "rate": 150,
        "volume": 0.85,
        "description": "Voix mystique et posée"
    },
    "dynamique": {
        "rate": 200,
        "volume": 0.95,
        "description": "Voix dynamique et énergique"
    },
    "douce": {
        "rate": 160,
        "volume": 0.8,
        "description": "Voix douce et apaisante"
    },
}

# === NUANCES ET JEUX DE VOIX ===

class VoiceModulator:
    """Module les phrases pour ajouter des nuances et éviter le ton robotique"""
    
    # Patterns de phrases avec variations
    GREETINGS = [
        "Bonjour ! Je suis Harmonie, votre assistante IA mystique.",
        "Salut ! Je suis Harmonie, ravie de vous rencontrer.",
        "Bonjour ! Je suis là pour vous aider avec plaisir.",
        "Hello ! Je suis Harmonie, votre compagne d'aventure IA.",
    ]
    
    FAREWELLS = [
        "À bientôt ! Prenez soin de vous.",
        "Au revoir ! J'espère vous revoir soon.",
        "Bonne journée ! N'hésitez pas si vous avez besoin de moi.",
        "À la prochaine ! Je serai là quand vous m'aurez besoin.",
    ]
    
    HESITATIONS = [
        "Hum... laissez-moi réfléchir...",
        "Intéressante question... je vais voir ce que je peux faire...",
        "Attendez une seconde... je consulte mes sortilèges...",
        "Ah, c'est une belle question...",
    ]
    
    ENCOURAGEMENTS = [
        "Excellente question !",
        "Je suis ravie que vous me posez ça !",
        "C'est tout à fait dans mon domaine de prédilection !",
        "Vous êtes toujours le bienvenu pour me questionner !",
    ]
    
    @staticmethod
    def add_personality(text: str, context: str = "neutral") -> str:
        """Ajoute de la personnalité à une réponse"""
        if context == "greeting":
            return random.choice(VoiceModulator.GREETINGS)
        elif context == "farewell":
            return random.choice(VoiceModulator.FAREWELLS)
        elif context == "thinking":
            return random.choice(VoiceModulator.HESITATIONS) + " " + text
        elif context == "encouragement":
            return random.choice(VoiceModulator.ENCOURAGEMENTS) + " " + text
        return text
    
    @staticmethod
    def add_filler_words(text: str, probability: float = 0.3) -> str:
        """Ajoute des mots de remplissage pour un ton plus naturel"""
        if random.random() > probability:
            return text
        
        fillers = ["euh", "hum", "voilà", "donc", "enfin", "bref"]
        words = text.split(' ')
        if len(words) < 3:
            return text
        
        # Insérer un filler à une position aléatoire (pas au début/fin)
        pos = random.randint(1, len(words) - 2)
        words.insert(pos, random.choice(fillers))
        return ' '.join(words)

# === SYNTHÈSE VOCALE ===

class HarmonieVoice:
    """Synthèse vocale avec profils et personnalité"""
    
    def __init__(self):
        self.engine = pyttsx3.init() if pyttsx3 is not None else None
        self.current_profile = "chaleureuse"
        self.available_voices = []
        if self.engine is not None:
            self._load_voices()
    
    def _load_voices(self):
        """Charge les voix disponibles"""
        try:
            self.available_voices = self.engine.getProperty('voices')
            # Trouver une voix française si possible
            for voice in self.available_voices:
                if 'french' in voice.name.lower() or 'fr' in voice.id.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
        except Exception as e:
            print(f"Erreur chargement voix: {e}")
    
    def set_profile(self, profile_name: str):
        """Change le profil de voix"""
        if profile_name in VOICE_PROFILES:
            self.current_profile = profile_name
            if self.engine is None:
                return
            profile = VOICE_PROFILES[profile_name]
            self.engine.setProperty('rate', profile["rate"])
            self.engine.setProperty('volume', profile["volume"])
    
    def speak(self, text: str, add_personality: bool = True, context: str = "neutral"):
        """Parle avec personnalité optionnelle"""
        if self.engine is None:
            return
        if add_personality:
            text = VoiceModulator.add_personality(text, context)
            text = VoiceModulator.add_filler_words(text, probability=0.2)
        
        # Nettoyer le texte pour TTS
        text = re.sub(r'https?://\S+', '[lien]', text)  # Remplacer URLs
        text = re.sub(r'\*\*', '', text)  # Enlever markdown bold
        text = re.sub(r'\*', '', text)  # Enlever markdown italic
        
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"Erreur TTS: {e}")
    
    def speak_list(self, voices_and_texts):
        """Parle une liste de (voice_id, text) en séquence"""
        if self.engine is None:
            return
        original_voice = self.engine.getProperty('voice')
        for voice_id, text in voices_and_texts:
            self.engine.setProperty('voice', voice_id)
            self.engine.say(text)
        self.engine.runAndWait()
        self.engine.setProperty('voice', original_voice)
    
    def list_voices(self):
        """Liste les voix disponibles"""
        for i, voice in enumerate(self.available_voices):
            print(f"  [{i}] {voice.name} ({voice.id})")
    
    def get_available_profiles(self):
        """Retourne la liste des profils disponibles"""
        return list(VOICE_PROFILES.keys())


if __name__ == "__main__":
    # Test
    voice = HarmonieVoice()
    print("Profils disponibles:", voice.get_available_profiles())
    print("\nTest avec personnalité...")
    voice.speak("Bonjour ! Comment allez-vous aujourd'hui ?", context="greeting")
