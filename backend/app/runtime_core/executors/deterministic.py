from __future__ import annotations

from typing import Any, Callable

from backend.app.runtime_core.schemas import AgentNodeSpec


class DeterministicExecutor:
    def __init__(self, *, engine: Callable[[dict[str, Any]], dict[str, Any]]):
        self.engine = engine

    def run(self, *, node: AgentNodeSpec, context: dict[str, Any]) -> dict[str, Any]:
        payload = self.engine(context)
        return {
            "executor_type": "deterministic",
            "node_name": node.name,
            "payload": payload,
        }
