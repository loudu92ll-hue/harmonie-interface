"""Pipeline perception, GraphRAG, priors et plan d’actions validé."""
import json
from pathlib import Path
from typing import Any, Dict, Optional

from harmonie_core.action_plan import OutlinesPlanValidator
from harmonie_core.graph_rag import GraphRAGMemory
from harmonie_core.media import VIDEO_SUFFIXES


class MultimodalReasoner:
    def __init__(self, vision_analyzer, graph_rag: Optional[GraphRAGMemory] = None, plan_generator=None, plan_validator=None):
        self.vision_analyzer = vision_analyzer
        self.graph_rag = graph_rag or GraphRAGMemory()
        self.plan_generator = plan_generator
        self.plan_validator = plan_validator or OutlinesPlanValidator()

    @staticmethod
    def _parse_plan(text: str) -> Dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
            cleaned = cleaned.rsplit("```", 1)[0]
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start >= 0 and end > start:
                return json.loads(cleaned[start : end + 1])
            raise

    @staticmethod
    def _adjust_priors(perception: Dict[str, Any], graph_results: list) -> Dict[str, Any]:
        perception_uncertainty = float(perception.get("uncertainty", 0.25))
        support = min(len(graph_results), 3)
        uncertainty = max(0.0, min(1.0, 0.65 - 0.15 * support + 0.25 * perception_uncertainty))
        return {
            "uncertainty": round(uncertainty, 3),
            "graph_support": support,
            "perception_uncertainty": perception_uncertainty,
        }

    def _prompt(self, problem: str, perception: str, graph_results: list, priors: Dict[str, Any]) -> str:
        return (
            f"Problème : {problem}\n"
            f"Perception de l’image : {perception}\n"
            f"Connaissance GraphRAG : {self.graph_rag.context(graph_results)}\n"
            f"Priors ajustés : {json.dumps(priors, ensure_ascii=False)}\n"
            "Produis uniquement un JSON avec objective, actions (step, description, verification), safety_check et uncertainty. "
            "Propose des actions non destructives et vérifiables."
        )

    def analyze(self, media_path: str, problem: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        context = context or {}
        path = Path(media_path).expanduser().resolve()
        if path.suffix.casefold() in VIDEO_SUFFIXES:
            frame_path = context.get("frame_path")
            if not frame_path:
                return {
                    "status": "clarification",
                    "response": "Fournis une frame du flux vidéo pour analyser le système.",
                    "solver": "multimodal_reasoner",
                }
            path = Path(frame_path).expanduser().resolve()
        if not path.is_file():
            return {"status": "error", "response": "Média local introuvable.", "solver": "multimodal_reasoner"}
        if self.vision_analyzer is None:
            return {"status": "skipped", "response": "Modèle de vision indisponible.", "solver": "multimodal_reasoner"}
        perception = self.vision_analyzer.analyze(str(path))
        if perception.get("status") != "ok":
            return {
                "status": "skipped" if perception.get("status") == "skipped" else "error",
                "response": perception.get("error", "Perception indisponible."),
                "solver": "multimodal_reasoner",
            }
        perception_text = perception.get("response", "")
        graph_results = self.graph_rag.query(f"{problem} {perception_text}")
        priors = self._adjust_priors(perception, graph_results)
        prompt = self._prompt(problem, perception_text, graph_results, priors)
        if self.plan_generator is None:
            from harmonie_connectors.ollama_client import generate_complex

            generated = generate_complex(prompt, system="Tu produis un plan JSON strict et sûr.", max_tokens=512)
        else:
            generated = self.plan_generator(prompt)
        if generated.get("status") != "ok":
            return {
                "status": "skipped" if generated.get("status") == "skipped" else "error",
                "response": generated.get("error", "Génération du plan indisponible."),
                "solver": "multimodal_reasoner",
                "graph_sources": [result["id"] for result in graph_results],
                "priors": priors,
            }
        try:
            plan = self._parse_plan(generated.get("response", ""))
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            return {"status": "error", "response": f"Plan JSON invalide : {error}", "solver": "multimodal_reasoner"}
        if not isinstance(plan, dict):
            return {"status": "error", "response": "Le plan JSON doit être un objet.", "solver": "multimodal_reasoner"}
        plan["uncertainty"] = priors["uncertainty"]
        validation = self.plan_validator.validate(plan)
        if not validation.get("valid"):
            return {
                "status": "error",
                "response": "Plan d’actions refusé par la validation.",
                "solver": "multimodal_reasoner",
                "validation": validation,
                "plan": plan,
                "graph_sources": [result["id"] for result in graph_results],
                "priors": priors,
            }
        return {
            "status": "ok",
            "response": json.dumps(plan, ensure_ascii=False),
            "solver": "multimodal_reasoner",
            "plan": plan,
            "perception": perception_text,
            "graph_sources": [result["id"] for result in graph_results],
            "priors": priors,
            "validation": validation,
        }
