"""Orchestrateur central des tâches Harmonie."""
from typing import Optional, Dict, Any

from harmonie_connectors.ollama_client import generate, generate_complex
from harmonie_core.code_generator import generate_code, is_code_request
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.knowledge_engine import KnowledgeEngine
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.blackboard import Blackboard


class Orchestrator:
    """Route une requête vers le composant le plus adapté."""

    def __init__(self, blackboard: Optional[Blackboard] = None):
        self.reasoning = ReasoningEngine()
        self.math_engine = MathEngine()
        self.logic_engine = LogicEngine()
        self.environment_engine = EnvironmentEngine()
        self.translation_engine = TranslationEngine()
        self.knowledge_engine = KnowledgeEngine()
        self.blackboard = blackboard or Blackboard()

    def answer(
        self,
        question: str,
        context: Optional[Dict[str, Any]] = None,
        ollama_available: bool = True,
    ) -> Dict[str, Any]:
        self.blackboard.update(context)
        context = self.blackboard.values
        intent = self.reasoning.analyze_question(question)
        self.blackboard.begin_question(intent)

        if is_code_request(question):
            return self._answer_code(question, ollama_available)

        local_results = [
            self.knowledge_engine.solve(question),
            self.math_engine.solve(question),
            self.logic_engine.solve(question),
            self.environment_engine.solve(question, context),
            self.translation_engine.solve(question),
        ]
        local_result = next((result for result in local_results if result is not None), None)
        if local_result is not None:
            route = local_result.get("method", "local")
            self.blackboard.record(route)
            return self._local_result(local_result, route)

        if self._needs_clarification(question, context):
            self.blackboard.set_uncertainty(1.0, "demande ambiguë ou contexte insuffisant")
            self.blackboard.record("clarification")
            return {
                "status": "clarification",
                "response": "Peux-tu préciser ta demande ? J’ai besoin de plus de contexte pour éviter de répondre à côté.",
                "solver": "uncertainty",
                "total_tokens": 0,
                "intent": intent,
                "uncertainty": 1.0,
                "blackboard": self.blackboard.snapshot(),
            }

        if not ollama_available:
            self.blackboard.record("skipped")
            return {
                "status": "skipped",
                "response": "",
                "solver": "ollama",
                "total_tokens": None,
                "intent": intent,
                "blackboard": self.blackboard.snapshot(),
            }

        prompt = self.reasoning.get_enhanced_prompt(
            question,
            environment=self._environment_text(context, ollama_available),
        )
        generate_func = (
            generate_complex
            if self.reasoning.requires_complex_model(question)
            else generate
        )
        result = generate_func(
            prompt,
            system=self.reasoning.system_prompt,
            max_tokens=self.reasoning.get_token_budget(question),
        )
        self.blackboard.record("ollama")
        return {
            "status": result["status"],
            "response": result.get("response", result.get("error", "")),
            "solver": "ollama",
            "total_tokens": result.get("total_tokens"),
            "model": result.get("model"),
            "intent": intent,
            "uncertainty": self.blackboard.uncertainty,
            "blackboard": self.blackboard.snapshot(),
            "raw_result": result,
        }

    def _local_result(self, local_result: Dict[str, Any], route: str) -> Dict[str, Any]:
        return {
            "status": "ok",
            "response": local_result["response"],
            "solver": route,
            "total_tokens": 0,
            "local": True,
            "intent": self.blackboard.intent,
            "uncertainty": self.blackboard.uncertainty,
            "blackboard": self.blackboard.snapshot(),
        }

    def _answer_code(self, question: str, ollama_available: bool) -> Dict[str, Any]:
        if not ollama_available:
            self.blackboard.record("code_skipped")
            return {
                "status": "skipped",
                "response": "",
                "solver": "code",
                "total_tokens": None,
                "intent": self.blackboard.intent,
                "blackboard": self.blackboard.snapshot(),
            }
        result = generate_code(question)
        self.blackboard.record("code")
        return {
            "status": result["status"],
            "response": result.get("code", result.get("error", "")),
            "solver": "code",
            "total_tokens": result.get("total_tokens"),
            "code": result.get("code"),
            "intent": self.blackboard.intent,
            "blackboard": self.blackboard.snapshot(),
            "raw_result": result,
        }

    @staticmethod
    def _needs_clarification(question: str, context: Dict[str, Any]) -> bool:
        if context.get("require_clarification"):
            return True
        normalized = question.strip().lower().strip(" ?!.")
        if normalized in {"ça", "cela", "ce", "qui", "quoi", "comment", "pourquoi", "et alors", "et ensuite"}:
            return True
        words = normalized.split()
        return len(words) <= 2 and normalized.startswith(("et ", "ça", "cela"))

    @staticmethod
    def _environment_text(context: Dict[str, Any], ollama_available: bool) -> str:
        tools = context.get("tools") or ["maths", "code", "voix"]
        tools_text = ", ".join(tools) if isinstance(tools, (list, tuple)) else str(tools)
        return (
            f"OS={context.get('os')}; "
            f"Ollama={'ok' if ollama_available else 'indisponible'}; outils={tools_text}"
        )
