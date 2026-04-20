from __future__ import annotations

from typing import Dict, Iterable

from .schemas import AgentNodeSpec


class AgentRegistry:
    def __init__(self, nodes: Dict[str, AgentNodeSpec]):
        self.nodes = nodes

    @classmethod
    def from_nodes(cls, nodes: Iterable[AgentNodeSpec]) -> 'AgentRegistry':
        return cls({node.name: node for node in nodes})
