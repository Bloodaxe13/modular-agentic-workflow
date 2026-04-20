from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Type

from openai import OpenAI
from pydantic import BaseModel

from .responses_runtime import build_responses_request
from .schemas import AgentPromptSpec, ResearchRunRequest, ResponsesRuntimeConfig


def _strict_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(schema, dict):
        schema_type = schema.get("type")
        if schema_type == "object":
            schema.setdefault("additionalProperties", False)
            properties = schema.get("properties", {})
            for key, value in properties.items():
                properties[key] = _strict_schema(value)
            schema["required"] = list(properties.keys())
        if schema_type == "array" and isinstance(schema.get("items"), dict):
            schema["items"] = _strict_schema(schema["items"])
        if "$defs" in schema:
            for key, value in schema["$defs"].items():
                schema["$defs"][key] = _strict_schema(value)
        for combiner in ("anyOf", "oneOf", "allOf"):
            if combiner in schema and isinstance(schema[combiner], list):
                schema[combiner] = [_strict_schema(item) if isinstance(item, dict) else item for item in schema[combiner]]
    return schema


def _api_model_name(model: str) -> str:
    if model == "gpt-5.4":
        return "gpt-5"
    if model == "gpt-5.4-mini":
        return "gpt-5-mini"
    return model


def _sanitize_tools(tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    sanitized: List[Dict[str, Any]] = []
    web_requested = False
    for tool in tools:
        tool_type = tool.get("type")
        if tool_type in {"web_search", "web_search_preview", "web_browse"}:
            web_requested = True
            continue
        sanitized.append(tool)
    if web_requested:
        sanitized.append({"type": "web_search_preview", "search_context_size": "medium"})
    return sanitized


def _message_text_from_payload(payload: Dict[str, Any]) -> str:
    texts: List[str] = []
    for item in payload.get("output", []) or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content", []) or []:
            if content.get("type") in {"output_text", "text"}:
                text = content.get("text") or ""
                if text:
                    texts.append(text)
    return "\n".join(texts).strip()


def _extract_response_text(agent_name: str, *, payload: Dict[str, Any], output_text: str) -> str:
    text = (output_text or "").strip()
    if text:
        return text
    fallback = _message_text_from_payload(payload)
    if fallback:
        return fallback
    status = payload.get("status")
    incomplete = payload.get("incomplete_details") or {}
    if status == "incomplete":
        reason = incomplete.get("reason", "unknown")
        raise ValueError(f"{agent_name} returned incomplete empty response: {reason}")
    raise ValueError(f"{agent_name} returned empty response_text with status={status or 'unknown'}")


@dataclass
class AgentExecutionResult:
    parsed: BaseModel
    response_text: str
    response_payload: Dict[str, Any] = field(default_factory=dict)


class OpenAIResponsesExecutor:
    def __init__(self, api_key: str | None = None, runtime_config: ResponsesRuntimeConfig | None = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.runtime_config = runtime_config or ResponsesRuntimeConfig()
        self.client = OpenAI(api_key=self.api_key)

    def run_agent(
        self,
        agent_name: str,
        *,
        run_request: ResearchRunRequest,
        context: Dict[str, Any],
        response_schema: Type[BaseModel],
        prompt_spec: AgentPromptSpec,
    ) -> AgentExecutionResult:
        request = build_responses_request(
            spec=prompt_spec,
            user_input=json.dumps(
                {
                    "ticker": run_request.ticker,
                    "company_name": run_request.company_name,
                    "exchange": run_request.exchange,
                    "focus": run_request.focus,
                    "context": context,
                },
                indent=2,
                ensure_ascii=False,
            ),
            runtime_config=self.runtime_config,
        )
        request["model"] = _api_model_name(request["model"])
        request["tools"] = _sanitize_tools(request.get("tools", []))
        request.pop("include", None)
        request["input"] = request.pop("input")
        request["text"] = {
            "format": {
                "type": "json_schema",
                "name": f"{agent_name}_output",
                "strict": True,
                "schema": _strict_schema(response_schema.model_json_schema()),
            }
        }
        response = self.client.responses.create(**request)
        payload = response.model_dump() if hasattr(response, "model_dump") else {}
        response_text = _extract_response_text(agent_name, payload=payload, output_text=getattr(response, "output_text", None) or "")
        parsed = response_schema.model_validate_json(response_text)
        if not payload:
            payload = {"output_text": response_text}
        return AgentExecutionResult(parsed=parsed, response_text=response_text, response_payload=payload)
