from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class AgentToolPolicy(BaseModel):
    use_web_search: bool = False
    use_web_browse: bool = False
    allowed_domains: List[str] = Field(default_factory=list)
    external_web_access: bool = True


class AgentPromptSpec(BaseModel):
    name: str
    stage: str
    role: str
    description: str
    system_prompt: str
    model: str = 'gpt-5.4'
    reasoning_effort: Optional[Literal['minimal', 'low', 'medium', 'high']] = 'medium'
    tool_policy: AgentToolPolicy = Field(default_factory=AgentToolPolicy)


class ResponsesRuntimeConfig(BaseModel):
    default_model: str = 'gpt-5.4'
    web_model: str = 'gpt-5.4-mini'
    default_reasoning_effort: Optional[Literal['minimal', 'low', 'medium', 'high']] = 'medium'
    max_output_tokens: Optional[int] = 12000


class ResearchRunRequest(BaseModel):
    ticker: str
    company_name: str
    exchange: Optional[str] = None
    focus: str = 'Build a GS-quality single-stock report.'


class AgentRequestPreview(BaseModel):
    agent_name: str
    request: Dict[str, Any]


class ResearchRunPreview(BaseModel):
    ticker: str
    company_name: str
    agent_requests: List[AgentRequestPreview]


class AgentExecutionPreview(BaseModel):
    run_dir: str
    final_report_path: str
    final_markdown_path: str
