from __future__ import annotations

import json
from typing import Any, Callable

from backend.app.gs_runtime.schemas import ResponsesRuntimeConfig
from backend.app.runtime_core.executors.responses_agent import ResponsesAgentExecutor
from backend.app.runtime_core.schemas import AgentNodeSpec


class HybridExecutor:
    def __init__(
        self,
        *,
        deterministic_engine: Callable[[dict[str, Any]], dict[str, Any]],
        request_builder: Callable[..., dict[str, Any]],
        runtime_config_overrides: dict[str, Any] | None = None,
    ):
        self.deterministic_engine = deterministic_engine
        self.responses_executor = ResponsesAgentExecutor(
            request_builder=request_builder,
            runtime_config_overrides=runtime_config_overrides or {},
        )
        self.runtime_config = ResponsesRuntimeConfig(**(runtime_config_overrides or {}))

    def preview(self, *, node: AgentNodeSpec, user_input: str, context: dict[str, Any]) -> dict[str, Any]:
        deterministic_payload = self.deterministic_engine(context)
        augmented_input = (
            f"{user_input}\n\n"
            f"Deterministic payload:\n{json.dumps(deterministic_payload, sort_keys=True)}"
        )
        request_preview = self.responses_executor.preview(node=node, user_input=augmented_input)
        return {
            "executor_type": "hybrid",
            "node_name": node.name,
            "deterministic_payload": deterministic_payload,
            "request": request_preview["request"],
        }
