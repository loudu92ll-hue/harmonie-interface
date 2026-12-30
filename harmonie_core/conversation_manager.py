"""
Harmonie - Sauvegarde des conversations
Persistance JSON avec historique complet
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

# Dossier de données
DATA_DIR = Path(__file__).parent.parent / "data"
CONVERSATIONS_FILE = DATA_DIR / "conversations.json"


class ConversationManager:
    """Gère la sauvegarde et la récupération des conversations"""
    
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.conversations = self._load()
    
    def _load(self) -> List[Dict[str, Any]]:
        """Charge les conversations depuis le fichier"""
        if CONVERSATIONS_FILE.exists():
            try:
                with open(CONVERSATIONS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Erreur chargement conversations: {e}")
                return []
        return []
    
    def _save(self):
        """Sauvegarde les conversations"""
        try:
            with open(CONVERSATIONS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.conversations, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erreur sauvegarde conversations: {e}")
    
    def add_message(self, role: str, content: str, metadata: Dict = None):
        """Ajoute un message à la conversation courante"""
        if not self.conversations:
            self.conversations.append({
                "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "created_at": datetime.now().isoformat(),
                "messages": []
            })
        
        current = self.conversations[-1]
        message = {
            "role": role,  # "user" ou "assistant"
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        current["messages"].append(message)
        self._save()
    
    def get_messages(self, limit: int = None) -> List[Dict[str, Any]]:
        """Retourne les messages de la conversation courante"""
        if not self.conversations:
            return []
        messages = self.conversations[-1]["messages"]
        if limit:
            return messages[-limit:]
        return messages
    
    def new_conversation(self):
        """Commence une nouvelle conversation"""
        self.conversations.append({
            "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "created_at": datetime.now().isoformat(),
            "messages": []
        })
        self._save()
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """Liste toutes les conversations"""
        return [
            {
                "id": c["id"],
                "created_at": c["created_at"],
                "message_count": len(c["messages"])
            }
            for c in self.conversations
        ]
    
    def load_conversation(self, conv_id: str):
        """Charge une conversation spécifique"""
        for conv in self.conversations:
            if conv["id"] == conv_id:
                return conv
        return None
    
    def clear_all(self):
        """Efface toutes les conversations"""
        self.conversations = []
        self._save()


if __name__ == "__main__":
    # Test
    mgr = ConversationManager()
    mgr.add_message("user", "Bonjour Harmonie !")
    mgr.add_message("assistant", "Bonjour ! Comment puis-je vous aider ?")
    print("Messages:", mgr.get_messages())
    print("Conversations:", mgr.list_conversations())
