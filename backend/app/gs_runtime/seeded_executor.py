from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Type

from pydantic import BaseModel

from .openai_executor import AgentExecutionResult
from .schemas import ResearchRunRequest


class SeededAgentExecutor:
    def __init__(self, seed_path: str | Path):
        self.seed_path = Path(seed_path)
        self.payload = json.loads(self.seed_path.read_text(encoding='utf-8'))

    def run_agent(self, agent_name: str, *, run_request: ResearchRunRequest, context: Dict[str, Any], response_schema: Type[BaseModel], prompt_spec: Any) -> AgentExecutionResult:
        if agent_name not in self.payload:
            raise KeyError(f'missing seeded payload for {agent_name}')
        raw = self.payload[agent_name]
        parsed = response_schema.model_validate(raw)
        return AgentExecutionResult(parsed=parsed, response_text=json.dumps(raw, indent=2, ensure_ascii=False), response_payload=raw)
