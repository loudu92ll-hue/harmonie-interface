"""
Harmonie - Module de reconnaissance vocale (STT)
Capture audio du micro + transcription avec faster_whisper
"""
import threading
import queue
import time

# Imports optionnels (installés sur le PC de l'utilisateur)
try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

# === CONFIGURATION ===
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_SIZE = 1024
FORMAT = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None

# Modèle Whisper (base = rapide, small = plus précis)
WHISPER_MODEL_SIZE = "base"
WHISPER_LANGUAGE = "fr"

# Détection de silence (arrêt automatique de l'enregistrement)
SILENCE_THRESHOLD = 0.02  # Seuil d'amplitude pour détecter le silence
SILENCE_DURATION = 3.0  # Secondes de silence avant arrêt auto


class SpeechToText:
    """Capture audio et transcription avec Whisper"""
    
    def __init__(self):
        self.audio = None
        self.stream = None
        self.model = None
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.recorded_frames = []
        
        self._init_audio()
        self._load_model()
    
    def _init_audio(self):
        """Initialise la capture audio"""
        if not PYAUDIO_AVAILABLE:
            print("⚠️ pyaudio non installé — STT désactivé")
            return
        
        try:
            self.audio = pyaudio.PyAudio()
            print("✓ Audio initialisé")
        except Exception as e:
            print(f"✗ Erreur audio: {e}")
    
    def _load_model(self):
        """Charge le modèle Whisper"""
        if not WHISPER_AVAILABLE:
            print("⚠️ faster_whisper non installé — STT désactivé")
            return
        
        try:
            self.model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
            print(f"✓ Modèle Whisper '{WHISPER_MODEL_SIZE}' chargé")
        except Exception as e:
            print(f"✗ Erreur chargement Whisper: {e}")
    
    def start_recording(self):
        """Démarre l'enregistrement audio"""
        if self.is_recording:
            return
        if not self.audio:
            print("✗ Audio non initialisé")
            return
        
        try:
            self.stream = self.audio.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=SAMPLE_RATE,
                input=True,
                frames_per_buffer=CHUNK_SIZE
            )
            self.is_recording = True
            self.recorded_frames = []
            
            # Thread de capture
            self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.capture_thread.start()
            
            print("🎤 Enregistrement démarré...")
        except Exception as e:
            print(f"✗ Erreur démarrage enregistrement: {e}")
    
    def _capture_loop(self):
        """Boucle de capture audio dans un thread"""
        while self.is_recording:
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                self.recorded_frames.append(data)
            except Exception as e:
                print(f"Erreur capture: {e}")
                break
    
    def stop_recording(self):
        """Arrête l'enregistrement et retourne l'audio"""
        if not self.is_recording:
            return None
        
        self.is_recording = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        print("⏹ Enregistrement arrêté")
        
        # Converter les frames en bytes
        audio_data = b''.join(self.recorded_frames)
        return audio_data
    
    def transcribe(self, audio_data: bytes) -> str:
        """Transcrit l'audio en texte avec Whisper"""
        if not self.model:
            print("✗ Modèle Whisper non chargé")
            return ""
        
        if not audio_data:
            return ""
        
        try:
            # Sauvegarder temporairement en WAV
            import wave
            import tempfile
            import os
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = tmp.name
                with wave.open(tmp_path, 'wb') as wf:
                    wf.setnchannels(CHANNELS)
                    wf.setsampwidth(self.audio.get_sample_size(FORMAT))
                    wf.setframerate(SAMPLE_RATE)
                    wf.writeframes(audio_data)
            
            # Transcrire
            segments, info = self.model.transcribe(
                tmp_path,
                language=WHISPER_LANGUAGE,
                vad_filter=True
            )
            
            text = " ".join([seg.text for seg in segments]).strip()
            
            # Nettoyer le fichier temporaire
            os.unlink(tmp_path)
            
            return text
        
        except Exception as e:
            print(f"✗ Erreur transcription: {e}")
            return ""
    
    def listen_and_transcribe(self, timeout: float = 10.0) -> str:
        """Écoute et transcrit en une seule appel (bloquant)"""
        print("🎤 Écoute... parlez maintenant")
        self.start_recording()
        
        time.sleep(timeout)
        
        audio_data = self.stop_recording()
        if audio_data:
            print("📝 Transcription en cours...")
            text = self.transcribe(audio_data)
            print(f"✓ Texte: {text}")
            return text
        
        return ""
    
    def cleanup(self):
        """Libère les ressources"""
        if self.stream:
            self.stream.close()
        if self.audio:
            self.audio.terminate()


if __name__ == "__main__":
    # Test
    stt = SpeechToText()
    print(f"pyaudio: {PYAUDIO_AVAILABLE}")
    print(f"whisper: {WHISPER_AVAILABLE}")
    
    if PYAUDIO_AVAILABLE and WHISPER_AVAILABLE:
        text = stt.listen_and_transcribe(timeout=5.0)
        print(f"Résultat: {text}")
    
    stt.cleanup()
