from __future__ import annotations

from pathlib import Path
from typing import Any

from .artifact_store import LocalArtifactStore
from .run_state import WorkflowRunState
from .schemas import AgentNodeSpec, ArtifactSpec


class GraphNodeRunner:
    def __init__(self, *, executors: dict[str, Any], artifact_store: LocalArtifactStore):
        self.executors = executors
        self.artifact_store = artifact_store

    def run_ready_node(self, *, state: WorkflowRunState, node_name: str, context: dict[str, Any]) -> dict[str, Any]:
        node: AgentNodeSpec = state.graph.nodes[node_name]
        executor = self.executors[node_name]
        state.mark_running(node_name)

        if hasattr(executor, "run"):
            execution_result = executor.run(node=node, context=context)
            payload = execution_result.get("payload", {})
        else:
            execution_result = executor.preview(node=node, user_input=context.get("user_input", ""))
            payload = execution_result

        written = []
        for artifact_type in node.output_artifacts:
            record = self.artifact_store.write_artifact(
                run=state.run,
                node_name=node_name,
                artifact_spec=ArtifactSpec(type=artifact_type),
                payload=payload,
            )
            state.record_artifact(record)
            written.append(record)

        state.mark_completed(node_name)
        state.refresh_ready_queue()
        return {
            "node_name": node_name,
            "execution_result": execution_result,
            "artifacts_written": written,
        }
