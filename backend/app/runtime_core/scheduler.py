from __future__ import annotations

from typing import List

from .agent_registry import AgentRegistry
from .graph import WorkflowGraph
from .run_state import WorkflowRunState
from .schemas import ExecutionQueueItem, NodeExecutionStatus, TriggerRequest


class RuntimeScheduler:
    def __init__(self, *, graph: WorkflowGraph, registry: AgentRegistry):
        self.graph = graph
        self.registry = registry

    def apply_trigger_requests(self, *, state: WorkflowRunState, trigger_requests: List[TriggerRequest]) -> List[ExecutionQueueItem]:
        scheduled: List[ExecutionQueueItem] = []
        available = {artifact.artifact_type for artifact in state.artifacts if artifact.status == 'validated'}
        for trigger in trigger_requests:
            source = self.graph.nodes[trigger.source_node]
            if trigger.target_node not in source.downstream_candidates:
                raise ValueError(f'{trigger.target_node} is not an allowed downstream candidate for {trigger.source_node}')
            if not all(required in available for required in trigger.required_artifacts):
                continue
            state.execution_index[trigger.target_node].status = NodeExecutionStatus.READY
            scheduled.append(ExecutionQueueItem(run_id=state.run.run_id, node_name=trigger.target_node, status=NodeExecutionStatus.READY, reason=trigger.reason))
        return scheduled
