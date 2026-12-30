"""Orchestrateur central des tâches Harmonie."""
from typing import Optional, Dict, Any

from harmonie_connectors.ollama_client import generate, generate_complex
from harmonie_core.code_generator import generate_code, is_code_request
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.reasoning_engine import ReasoningEngine


class Orchestrator:
    """Route une requête vers le composant le plus adapté."""

    def __init__(self):
        self.reasoning = ReasoningEngine()
        self.math_engine = MathEngine()
        self.logic_engine = LogicEngine()
        self.environment_engine = EnvironmentEngine()
        self.translation_engine = TranslationEngine()

    def answer(
        self,
        question: str,
        context: Optional[Dict[str, Any]] = None,
        ollama_available: bool = True,
    ) -> Dict[str, Any]:
        context = context or {}
        if is_code_request(question):
            return self._answer_code(question, ollama_available)

        local_results = [
            self.math_engine.solve(question),
            self.logic_engine.solve(question),
            self.environment_engine.solve(question, context),
            self.translation_engine.solve(question),
        ]
        local_result = next((result for result in local_results if result is not None), None)
        if local_result is not None:
            return {
                "status": "ok",
                "response": local_result["response"],
                "solver": local_result.get("method", "local"),
                "total_tokens": 0,
                "local": True,
            }

        if not ollama_available:
            return {"status": "skipped", "response": "", "solver": "ollama", "total_tokens": None}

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
        return {
            "status": result["status"],
            "response": result.get("response", result.get("error", "")),
            "solver": "ollama",
            "total_tokens": result.get("total_tokens"),
            "model": result.get("model"),
            "raw_result": result,
        }

    def _answer_code(self, question: str, ollama_available: bool) -> Dict[str, Any]:
        if not ollama_available:
            return {"status": "skipped", "response": "", "solver": "code", "total_tokens": None}
        result = generate_code(question)
        return {
            "status": result["status"],
            "response": result.get("code", result.get("error", "")),
            "solver": "code",
            "total_tokens": result.get("total_tokens"),
            "code": result.get("code"),
            "raw_result": result,
        }

    @staticmethod
    def _environment_text(context: Dict[str, Any], ollama_available: bool) -> str:
        tools = context.get("tools") or ["maths", "code", "voix"]
        tools_text = ", ".join(tools) if isinstance(tools, (list, tuple)) else str(tools)
        return (
            f"OS={context.get('os')}; "
            f"Ollama={'ok' if ollama_available else 'indisponible'}; outils={tools_text}"
        )
