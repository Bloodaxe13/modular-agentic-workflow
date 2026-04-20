from __future__ import annotations

from typing import Any, Callable

from backend.app.gs_runtime.schemas import AgentPromptSpec, AgentToolPolicy, ResponsesRuntimeConfig
from backend.app.runtime_core.schemas import AgentNodeSpec


class ResponsesAgentExecutor:
    def __init__(self, *, request_builder: Callable[..., dict[str, Any]], runtime_config_overrides: dict[str, Any] | None = None):
        self.request_builder = request_builder
        self.runtime_config = ResponsesRuntimeConfig(**(runtime_config_overrides or {}))

    def _to_prompt_spec(self, node: AgentNodeSpec) -> AgentPromptSpec:
        return AgentPromptSpec(
            name=node.name,
            stage=node.stage,
            role=node.role,
            description=node.description,
            system_prompt=node.prompt_template,
            tool_policy=AgentToolPolicy(
                use_web_search=node.tool_policy.use_web_search,
                use_web_browse=node.tool_policy.use_web_browse,
                allowed_domains=getattr(node.tool_policy, 'allowed_domains', []),
                external_web_access=getattr(node.tool_policy, 'external_web_access', True),
            ),
        )

    def preview(self, *, node: AgentNodeSpec, user_input: str) -> dict[str, Any]:
        spec = self._to_prompt_spec(node)
        request = self.request_builder(spec=spec, user_input=user_input, runtime_config=self.runtime_config)
        return {
            "executor_type": "responses_agent",
            "node_name": node.name,
            "request": request,
        }
