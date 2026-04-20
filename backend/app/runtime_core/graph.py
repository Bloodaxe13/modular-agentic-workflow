from __future__ import annotations

from typing import Dict, Iterable

from .schemas import AgentNodeSpec


class WorkflowGraph:
    def __init__(self, nodes: Iterable[AgentNodeSpec]):
        self.nodes: Dict[str, AgentNodeSpec] = {node.name: node for node in nodes}
