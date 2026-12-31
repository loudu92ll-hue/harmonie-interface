"""GraphRAG local léger pour récupérer et relier des connaissances techniques."""
import re
import unicodedata
from typing import Any, Dict, List, Optional


DEFAULT_NODES = [
    {
        "id": "refroidissement",
        "title": "Système de refroidissement",
        "content": "Un schéma avec ventilateur, capteur de température et alimentation. Une surchauffe peut venir d’un capteur déconnecté ou d’un ventilateur bloqué.",
        "tags": ["température", "ventilateur", "capteur", "surchauffe", "schéma"],
    },
    {
        "id": "alimentation",
        "title": "Alimentation électrique",
        "content": "Vérifier la tension et les connexions avant de modifier le code ou le câblage.",
        "tags": ["alimentation", "tension", "connexion", "électrique"],
    },
    {
        "id": "supervision",
        "title": "Supervision et alertes",
        "content": "Le tableau de bord doit afficher une alerte et une vérification après correction.",
        "tags": ["supervision", "alerte", "tableau", "contrôle"],
    },
    {
        "id": "securite",
        "title": "Sécurité des interventions",
        "content": "Ne pas exécuter de commande destructive ; privilégier des vérifications non destructives.",
        "tags": ["sécurité", "commande", "destructive", "validation"],
    },
]

DEFAULT_EDGES = [
    ("refroidissement", "alimentation"),
    ("refroidissement", "supervision"),
    ("refroidissement", "securite"),
]


def normalize_graph_text(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


class GraphRAGMemory:
    def __init__(self, nodes: Optional[List[Dict[str, Any]]] = None, edges=None):
        self.nodes = {node["id"]: dict(node) for node in (nodes or DEFAULT_NODES)}
        self.edges = list(edges or DEFAULT_EDGES)

    def add_node(self, node: Dict[str, Any]) -> None:
        self.nodes[node["id"]] = dict(node)

    def query(self, text: str, limit: int = 3) -> List[Dict[str, Any]]:
        tokens = set(re.findall(r"\w+", normalize_graph_text(text), flags=re.UNICODE))
        scored = []
        for node_id, node in self.nodes.items():
            haystack = normalize_graph_text(" ".join([node_id, node.get("title", ""), node.get("content", ""), " ".join(node.get("tags", []))]))
            score = sum(1 for token in tokens if token in haystack)
            if score:
                scored.append((score, node_id))
        scored.sort(key=lambda item: (-item[0], item[1]))
        results = []
        for score, node_id in scored[:limit]:
            node = dict(self.nodes[node_id])
            node["score"] = score
            node["related"] = [
                self.nodes[other]["title"]
                for left, other in self.edges
                if left == node_id and other in self.nodes
            ] + [
                self.nodes[other]["title"]
                for other, left in self.edges
                if left == node_id and other in self.nodes
            ]
            results.append(node)
        return results

    @staticmethod
    def context(results: List[Dict[str, Any]]) -> str:
        return "\n".join(f"{result['title']} : {result['content']}" for result in results)
