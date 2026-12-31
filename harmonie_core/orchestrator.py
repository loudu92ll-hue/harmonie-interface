"""Orchestrateur central des tâches Harmonie."""
from typing import Optional, Dict, Any, Iterator

from harmonie_connectors.ollama_client import (
    COMPLEX_MODEL,
    DEFAULT_MODEL,
    generate,
    generate_complex,
    generate_stream,
)
from harmonie_core.code_generator import generate_code, is_code_request
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.knowledge_engine import KnowledgeEngine
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.rewrite_engine import extract_source, local_rewrite, response_is_valid
from harmonie_core.blackboard import Blackboard
from harmonie_core.media import MediaEngine
from harmonie_core.structured_output import validate_response_payload
from harmonie_core.vector_memory import LocalVectorMemory


class Orchestrator:
    """Route une requête vers le composant le plus adapté avec un contexte isolé."""

    def __init__(
        self,
        blackboard: Optional[Blackboard] = None,
        media_engine: Optional[MediaEngine] = None,
        memory: Optional[LocalVectorMemory] = None,
    ):
        self.reasoning = ReasoningEngine()
        self.math_engine = MathEngine()
        self.logic_engine = LogicEngine()
        self.environment_engine = EnvironmentEngine()
        self.translation_engine = TranslationEngine()
        self.knowledge_engine = KnowledgeEngine()
        self.blackboard = blackboard or Blackboard()
        self.media_engine = media_engine if media_engine is not None else MediaEngine()
        self.memory = memory

    def _new_board(self, context: Optional[Dict[str, Any]]) -> Blackboard:
        board = Blackboard(dict(self.blackboard.values))
        board.update({key: value for key, value in (context or {}).items() if not callable(value)})
        board.trace.clear()
        return board

    def _rewrite_memory_context(self, question: str):
        if not self.memory or not self.reasoning.is_rewrite_request(question):
            return "", []
        source = extract_source(question) or question
        records = self.memory.search(source, limit=2, threshold=-1.0)
        excerpts = []
        memory_ids = []
        for record in records:
            text = record.get("text", "").strip()
            if text:
                excerpts.append(text[:400])
                memory_ids.append(record["id"])
        if not excerpts:
            return "", []
        context = "Textes antérieurs à utiliser comme références de style et de vocabulaire :\n" + "\n".join(excerpts)
        return context, memory_ids

    def _prepare(self, question: str, context: Optional[Dict[str, Any]], ollama_available: bool):
        board = self._new_board(context)
        intent = self.reasoning.analyze_question(question)
        board.begin_question(intent)

        if is_code_request(question):
            return board, intent, ("code", None)

        media_context = dict(board.values)
        if context and callable(context.get("progress_callback")):
            media_context["progress_callback"] = context["progress_callback"]
        media_result = self.media_engine.solve(question, context=media_context)
        if media_result is not None:
            return board, intent, ("local", media_result)

        local_results = [
            self.knowledge_engine.solve(question),
            self.math_engine.solve(question),
            self.logic_engine.solve(question),
            self.environment_engine.solve(question, board.values),
            self.translation_engine.solve(question),
        ]
        local_result = next((result for result in local_results if result is not None), None)
        if local_result is not None:
            return board, intent, ("local", local_result)

        if self._needs_clarification(question, board.values):
            board.set_uncertainty(1.0, "demande ambiguë ou contexte insuffisant")
            board.record("clarification")
            return board, intent, ("clarification", None)

        if not ollama_available:
            board.record("skipped")
            return board, intent, ("skipped", None)

        memory_context, memory_ids = self._rewrite_memory_context(question)
        if memory_ids:
            board.update({"rewrite_memory_ids": memory_ids})
        prompt = self.reasoning.get_enhanced_prompt(
            question,
            environment=self._environment_text(board.values, ollama_available),
            previous_response=board.values.get("previous_response", ""),
            memory_context=memory_context,
            writing_mode=board.values.get("writing_mode", board.values.get("style", "")),
        )
        generate_func = (
            generate_complex
            if self.reasoning.requires_complex_model(question)
            else generate
        )
        return board, intent, ("model", (prompt, generate_func))

    def answer(
        self,
        question: str,
        context: Optional[Dict[str, Any]] = None,
        ollama_available: bool = True,
    ) -> Dict[str, Any]:
        board, intent, route = self._prepare(question, context, ollama_available)
        result = self._execute_route(route, question, ollama_available, board)
        return self._finalize(result, question, board)

    def answer_stream(
        self,
        question: str,
        context: Optional[Dict[str, Any]] = None,
        ollama_available: bool = True,
    ) -> Iterator[Dict[str, Any]]:
        board, intent, route = self._prepare(question, context, ollama_available)
        if route[0] != "model":
            result = self._finalize(
                self._execute_route(route, question, ollama_available, board),
                question,
                board,
            )
            yield {"type": "status", "text": result.get("response", "")}
            yield {"type": "done", "result": result}
            return

        prompt, generate_func = route[1]
        if self.reasoning.is_rewrite_request(question):
            result = self._finalize(
                self._execute_route(route, question, ollama_available, board),
                question,
                board,
            )
            yield {"type": "status", "text": result.get("response", "")}
            yield {"type": "done", "result": result}
            return
        complex_requested = generate_func is generate_complex
        model = COMPLEX_MODEL if complex_requested else DEFAULT_MODEL
        max_tokens = self.reasoning.get_token_budget(question)
        system_prompt = self._model_system_prompt(question)
        accumulated = ""
        for event in self._stream_model(prompt, model, complex_requested, max_tokens, system_prompt):
            if event["type"] == "delta":
                fragment = event.get("response", "")
                accumulated += fragment
                yield {"type": "delta", "text": fragment}
                continue
            if event["type"] == "error":
                result = {
                    "status": "error",
                    "response": event.get("error", "Erreur Ollama"),
                    "solver": "ollama",
                    "total_tokens": None,
                    "model": model,
                }
                yield {"type": "error", "error": result["response"]}
                yield {"type": "done", "result": self._finalize(result, question, board)}
                return
            result = event["result"]
            result["response"] = accumulated
            result["solver"] = "ollama"
            board.record("ollama")
            yield {"type": "done", "result": self._finalize(result, question, board)}
            return
        result = {
            "status": "error",
            "response": "Le flux Ollama s’est terminé sans réponse.",
            "solver": "ollama",
            "total_tokens": None,
        }
        yield {"type": "done", "result": self._finalize(result, question, board)}

    def _model_system_prompt(self, question: str) -> str:
        if self.reasoning.is_rewrite_request(question):
            return self.reasoning.rewrite_system_prompt
        return self.reasoning.system_prompt

    def _stream_model(
        self,
        prompt: str,
        model: str,
        complex_requested: bool,
        max_tokens: int,
        system_prompt: Optional[str] = None,
    ):
        system_prompt = system_prompt or self.reasoning.system_prompt
        for event in generate_stream(
            prompt,
            model=model,
            system=system_prompt,
            max_tokens=max_tokens,
        ):
            if complex_requested and event["type"] == "error" and event.get("error") != "Timeout":
                for fallback in generate_stream(
                    prompt,
                    model=DEFAULT_MODEL,
                    system=system_prompt,
                    max_tokens=max_tokens,
                ):
                    fallback["fallback_to_default"] = True
                    yield fallback
                return
            yield event

    def _validate_rewrite(self, question: str, prompt: str, result: Dict[str, Any]) -> Dict[str, Any]:
        if not self.reasoning.is_rewrite_request(question) or result.get("status") != "ok":
            return result
        if not extract_source(question):
            return result
        if response_is_valid(question, result.get("response", "")):
            return result
        fallback = local_rewrite(question)
        if fallback and response_is_valid(question, fallback):
            fallback_result = dict(result)
            fallback_result["response"] = fallback
            fallback_result["rewrite_fallback"] = True
            return fallback_result
        retry = generate(
            prompt,
            model=DEFAULT_MODEL,
            system=self.reasoning.rewrite_system_prompt,
            max_tokens=self.reasoning.get_token_budget(question),
        )
        if retry.get("status") == "ok" and response_is_valid(question, retry.get("response", "")):
            retry["retry_to_default"] = True
            return retry
        return {
            "status": "error",
            "error": retry.get("error") or "La réécriture a produit une réponse invalide.",
            "response": retry.get("error") or "La réécriture a produit une réponse invalide.",
            "raw_result": result,
        }

    def _execute_route(self, route, question: str, ollama_available: bool, board: Blackboard):
        kind, payload = route
        if kind == "local":
            route_name = payload.get("method", payload.get("solver", "local"))
            board.record(route_name)
            return self._local_result(payload, route_name, board)
        if kind == "code":
            return self._answer_code(question, ollama_available, board)
        if kind == "clarification":
            return {
                "status": "clarification",
                "response": "Peux-tu préciser ta demande ? J’ai besoin de plus de contexte pour éviter de répondre à côté.",
                "solver": "uncertainty",
                "total_tokens": 0,
                "intent": board.intent,
                "uncertainty": board.uncertainty,
                "blackboard": board.snapshot(),
            }
        if kind == "skipped":
            return {
                "status": "skipped",
                "response": "",
                "solver": "ollama",
                "total_tokens": None,
                "intent": board.intent,
                "blackboard": board.snapshot(),
            }
        prompt, generate_func = payload
        result = generate_func(
            prompt,
            system=self._model_system_prompt(question),
            max_tokens=self.reasoning.get_token_budget(question),
        )
        result = self._validate_rewrite(question, prompt, result)
        board.record("rewrite_local" if result.get("rewrite_fallback") else "ollama")
        return {
            "status": result["status"],
            "response": result.get("response", result.get("error", "")),
            "solver": "rewrite_local" if result.get("rewrite_fallback") else "ollama",
            "total_tokens": result.get("total_tokens"),
            "model": result.get("model"),
            "memory_ids": board.values.get("rewrite_memory_ids", []),
            "intent": board.intent,
            "uncertainty": board.uncertainty,
            "blackboard": board.snapshot(),
            "raw_result": result,
        }

    def _local_result(self, local_result: Dict[str, Any], route: str, board: Blackboard) -> Dict[str, Any]:
        result = {
            "status": local_result.get("status", "ok"),
            "response": local_result.get("response", ""),
            "solver": route,
            "total_tokens": 0,
            "local": True,
            "attachments": local_result.get("attachments", []),
            "intent": board.intent,
            "uncertainty": board.uncertainty,
            "blackboard": board.snapshot(),
        }
        for key in ("action", "error", "plan", "priors", "graph_sources", "perception", "validation", "backend", "attempts", "total_elapsed_s"):
            if key in local_result:
                result[key] = local_result[key]
        return result

    def _answer_code(self, question: str, ollama_available: bool, board: Blackboard) -> Dict[str, Any]:
        if not ollama_available:
            board.record("code_skipped")
            return {
                "status": "skipped",
                "response": "",
                "solver": "code",
                "total_tokens": None,
                "intent": board.intent,
                "blackboard": board.snapshot(),
            }
        result = generate_code(question)
        board.record("code")
        return {
            "status": result["status"],
            "response": result.get("code", result.get("error", "")),
            "solver": "code",
            "total_tokens": result.get("total_tokens"),
            "code": result.get("code"),
            "intent": board.intent,
            "blackboard": board.snapshot(),
            "raw_result": result,
        }

    def _finalize(self, result: Dict[str, Any], question: str, board: Blackboard) -> Dict[str, Any]:
        result.setdefault("intent", board.intent)
        result.setdefault("uncertainty", board.uncertainty)
        result.setdefault("blackboard", board.snapshot())
        validation = validate_response_payload(result)
        result["schema_valid"] = validation["valid"]
        if not validation["valid"]:
            result["status"] = "error"
            result["response"] = "Réponse interne invalide."
            result["schema_errors"] = validation["errors"]
        if self.memory is not None and result.get("status") == "ok":
            try:
                record = self.memory.add(
                    f"Question : {question}\nRéponse : {result.get('response', '')}",
                    metadata={
                        "intent": board.intent,
                        "solver": result.get("solver"),
                        "attachments": result.get("attachments", []),
                        "rewrite": self.reasoning.is_rewrite_request(question),
                        "writing_mode": board.values.get("writing_mode", board.values.get("style", "")),
                    },
                )
                result["memory_id"] = record["id"]
            except Exception as error:
                result["memory_error"] = str(error)
        return result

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
