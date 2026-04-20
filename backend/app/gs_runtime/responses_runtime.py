from __future__ import annotations

from typing import Any, Dict, List

from .schemas import AgentPromptSpec, ResponsesRuntimeConfig


def _build_tools(spec: AgentPromptSpec) -> List[Dict[str, Any]]:
    tools: List[Dict[str, Any]] = []
    if spec.tool_policy.use_web_search:
        tool: Dict[str, Any] = {
            "type": "web_search",
            "external_web_access": spec.tool_policy.external_web_access,
        }
        if spec.tool_policy.allowed_domains:
            tool["filters"] = {"allowed_domains": spec.tool_policy.allowed_domains}
        tools.append(tool)
    if spec.tool_policy.use_web_browse:
        tools.append({"type": "web_browse"})
    return tools


def build_responses_request(*, spec: AgentPromptSpec, user_input: str, runtime_config: ResponsesRuntimeConfig) -> Dict[str, Any]:
    model = spec.model or runtime_config.default_model
    if (spec.tool_policy.use_web_search or spec.tool_policy.use_web_browse) and model == runtime_config.default_model:
        model = runtime_config.web_model
    request: Dict[str, Any] = {
        "model": model,
        "input": user_input,
        "instructions": spec.system_prompt,
        "tools": _build_tools(spec),
    }
    reasoning_effort = spec.reasoning_effort if spec.reasoning_effort is not None else runtime_config.default_reasoning_effort
    if reasoning_effort and str(model).startswith('gpt-5'):
        request["reasoning"] = {"effort": reasoning_effort}
    if runtime_config.max_output_tokens is not None:
        request["max_output_tokens"] = runtime_config.max_output_tokens
    if spec.tool_policy.use_web_search:
        request["include"] = ["web_search_call.action.sources"]
    return request
