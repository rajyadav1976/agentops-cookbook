"""LangGraph / LangChain instrumentation via callback handler.

Emits OpenTelemetry spans following the GenAI semantic conventions (draft).
Tracks LLM calls, tool calls, chain steps, with token cost calculation and
loop-detection heuristic.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import Any
from uuid import UUID

from opentelemetry import trace
from opentelemetry.trace import Span, Status, StatusCode

from agentops_cookbook.pricing import calculate_cost
from agentops_cookbook.tracer import setup_tracer

# Loop detection: warn if same (tool, args-hash) called > threshold times within a run
_LOOP_THRESHOLD = 3
_MAX_ARG_LEN = 200


def _truncate(value: Any, limit: int = _MAX_ARG_LEN) -> str:
    s = str(value)
    return s if len(s) <= limit else s[:limit] + "...[truncated]"


def _arg_signature(name: str, inputs: Any) -> str:
    """Stable signature for loop detection."""
    try:
        return f"{name}::{json.dumps(inputs, sort_keys=True, default=str)[:_MAX_ARG_LEN]}"
    except Exception:
        return f"{name}::{_truncate(inputs)}"


class AgentOpsCallbackHandler:
    """LangChain BaseCallbackHandler-compatible OTel emitter.

    Implemented duck-typed to avoid hard dependency on langchain-core at import time.
    """

    def __init__(self, service_name: str = "agentops") -> None:
        self._tracer = setup_tracer(service_name)
        self._spans: dict[UUID, Span] = {}
        self._starts: dict[UUID, float] = {}
        self._tool_calls: Counter[str] = Counter()

    # ---- LLM ----
    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        model = (
            kwargs.get("invocation_params", {}).get("model")
            or serialized.get("name")
            or "unknown"
        )
        span = self._tracer.start_span(f"llm.{model}")
        span.set_attribute("gen_ai.system", "openai")
        span.set_attribute("gen_ai.request.model", str(model))
        span.set_attribute("gen_ai.prompt.0.content", _truncate(prompts[0] if prompts else ""))
        self._spans[run_id] = span
        self._starts[run_id] = time.time()

    def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[list[Any]],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        model = (
            kwargs.get("invocation_params", {}).get("model")
            or serialized.get("name")
            or "unknown"
        )
        span = self._tracer.start_span(f"chat.{model}")
        span.set_attribute("gen_ai.system", "openai")
        span.set_attribute("gen_ai.request.model", str(model))
        if messages and messages[0]:
            span.set_attribute("gen_ai.prompt.0.content", _truncate(messages[0][-1]))
        self._spans[run_id] = span
        self._starts[run_id] = time.time()

    def on_llm_end(self, response: Any, *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        start = self._starts.pop(run_id, None)
        if span is None:
            return
        try:
            usage = (
                getattr(response, "llm_output", {}) or {}
            ).get("token_usage", {}) or {}
            in_tokens = int(usage.get("prompt_tokens", 0))
            out_tokens = int(usage.get("completion_tokens", 0))
            model = span.attributes.get("gen_ai.request.model", "unknown")  # type: ignore[union-attr]

            span.set_attribute("gen_ai.usage.input_tokens", in_tokens)
            span.set_attribute("gen_ai.usage.output_tokens", out_tokens)
            cost_usd = calculate_cost(str(model), in_tokens, out_tokens)
            span.set_attribute("gen_ai.usage.cost_usd", cost_usd)
            if start:
                span.set_attribute("gen_ai.latency_ms", int((time.time() - start) * 1000))
            span.set_status(Status(StatusCode.OK))
        finally:
            span.end()

    def on_llm_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        self._starts.pop(run_id, None)
        if span is None:
            return
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, str(error)))
        span.end()

    # ---- Tool ----
    def on_tool_start(
        self,
        serialized: dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        name = serialized.get("name", "tool")
        span = self._tracer.start_span(f"tool.{name}")
        span.set_attribute("tool.name", name)
        span.set_attribute("tool.input", _truncate(input_str))

        # Loop detection
        sig = _arg_signature(name, input_str)
        self._tool_calls[sig] += 1
        if self._tool_calls[sig] > _LOOP_THRESHOLD:
            span.set_attribute("agentops.loop_detected", True)
            span.set_attribute("agentops.loop_count", self._tool_calls[sig])
            span.add_event(
                "loop_detected",
                {"tool": name, "call_count": self._tool_calls[sig]},
            )

        self._spans[run_id] = span
        self._starts[run_id] = time.time()

    def on_tool_end(self, output: Any, *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        start = self._starts.pop(run_id, None)
        if span is None:
            return
        span.set_attribute("tool.output", _truncate(output))
        if start:
            span.set_attribute("tool.latency_ms", int((time.time() - start) * 1000))
        span.set_status(Status(StatusCode.OK))
        span.end()

    def on_tool_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        self._starts.pop(run_id, None)
        if span is None:
            return
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, str(error)))
        span.end()

    # ---- Chain / Graph step ----
    def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        name = serialized.get("name") or kwargs.get("name") or "chain"
        span = self._tracer.start_span(f"step.{name}")
        span.set_attribute("step.name", name)
        span.set_attribute("step.input", _truncate(inputs))
        self._spans[run_id] = span
        self._starts[run_id] = time.time()

    def on_chain_end(self, outputs: dict[str, Any], *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        start = self._starts.pop(run_id, None)
        if span is None:
            return
        span.set_attribute("step.output", _truncate(outputs))
        if start:
            span.set_attribute("step.latency_ms", int((time.time() - start) * 1000))
        span.set_status(Status(StatusCode.OK))
        span.end()

    def on_chain_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        span = self._spans.pop(run_id, None)
        self._starts.pop(run_id, None)
        if span is None:
            return
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, str(error)))
        span.end()


def instrument(graph: Any, service_name: str = "agentops") -> Any:
    """Attach OTel instrumentation to a LangGraph / LangChain Runnable.

    Returns the same graph with callbacks bound via `with_config`.
    The original graph is unchanged; reassign the returned object.

    Example:
        graph = build_my_agent()
        graph = instrument(graph, service_name="my-agent")
        graph.invoke({"input": "..."})
    """
    handler = AgentOpsCallbackHandler(service_name=service_name)

    if hasattr(graph, "with_config"):
        return graph.with_config({"callbacks": [handler]})

    # Fallback: stash on object for manual passing
    graph._agentops_handler = handler  # noqa: SLF001
    return graph
