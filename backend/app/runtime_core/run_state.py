from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .graph import WorkflowGraph
from .schemas import (
    ArtifactRecord,
    ExecutionQueueItem,
    NodeExecutionRecord,
    NodeExecutionStatus,
    VerificationDecision,
    WorkflowRun,
)


@dataclass
class WorkflowRunState:
    run: WorkflowRun
    graph: WorkflowGraph
    execution_index: Dict[str, NodeExecutionRecord] = field(default_factory=dict)
    artifacts: List[ArtifactRecord] = field(default_factory=list)

    @classmethod
    def initialize(cls, *, graph: WorkflowGraph, run: WorkflowRun) -> "WorkflowRunState":
        execution_index: Dict[str, NodeExecutionRecord] = {}
        for name, node in graph.nodes.items():
            status = NodeExecutionStatus.READY if not node.input_artifacts else NodeExecutionStatus.WAITING_FOR_DEPENDENCIES
            execution_index[name] = NodeExecutionRecord(run_id=run.run_id, node_name=name, status=status)
        return cls(run=run, graph=graph, execution_index=execution_index)

    def record_artifact(self, artifact: ArtifactRecord) -> None:
        self.artifacts.append(artifact)

    def artifact_types(self) -> set[str]:
        return {artifact.artifact_type for artifact in self.artifacts if artifact.status == "validated"}

    def _has_required(self, node_name: str) -> bool:
        node = self.graph.nodes[node_name]
        types = self.artifact_types()
        return all(required in types for required in node.input_artifacts)

    def refresh_ready_queue(self) -> None:
        for node_name, record in self.execution_index.items():
            if record.status in {NodeExecutionStatus.COMPLETED, NodeExecutionStatus.RUNNING}:
                continue
            if self._has_required(node_name):
                if record.status != NodeExecutionStatus.REJECTED_BY_VERIFIER:
                    record.status = NodeExecutionStatus.READY
            elif self.graph.nodes[node_name].input_artifacts:
                record.status = NodeExecutionStatus.WAITING_FOR_DEPENDENCIES

    def ready_queue(self) -> List[ExecutionQueueItem]:
        self.refresh_ready_queue()
        return [
            ExecutionQueueItem(run_id=self.run.run_id, node_name=name, status=record.status, reason=record.reason or "dependency_satisfied")
            for name, record in self.execution_index.items()
            if record.status == NodeExecutionStatus.READY
        ]

    def mark_running(self, node_name: str) -> None:
        self.execution_index[node_name].status = NodeExecutionStatus.RUNNING

    def mark_completed(self, node_name: str) -> None:
        self.execution_index[node_name].status = NodeExecutionStatus.COMPLETED

    def mark_ready(self, node_name: str, *, reason: str | None = None) -> ExecutionQueueItem:
        record = self.execution_index[node_name]
        record.status = NodeExecutionStatus.READY
        record.reason = reason
        return ExecutionQueueItem(run_id=self.run.run_id, node_name=node_name, status=NodeExecutionStatus.READY, reason=reason or "dependency_satisfied")

    def apply_revision_outcome(self, *, source_node: str, outcome: dict) -> list[ExecutionQueueItem]:
        scheduled: list[ExecutionQueueItem] = []
        decision = outcome.get("decision")
        if decision == VerificationDecision.REVISE:
            self.execution_index[source_node].status = NodeExecutionStatus.REJECTED_BY_VERIFIER
            for target in outcome.get("revision_targets", []):
                scheduled.append(self.mark_ready(target, reason="revision_requested"))
        elif decision == VerificationDecision.FAIL_TERMINAL:
            self.execution_index[source_node].status = NodeExecutionStatus.FAILED_TERMINAL
        return scheduled
