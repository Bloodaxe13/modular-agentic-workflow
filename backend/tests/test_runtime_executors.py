from backend.app.gs_runtime.responses_runtime import build_responses_request
from backend.app.runtime_core.executors.deterministic import DeterministicExecutor
from backend.app.runtime_core.executors.hybrid import HybridExecutor
from backend.app.runtime_core.executors.responses_agent import ResponsesAgentExecutor
from backend.app.runtime_core.schemas import AgentNodeSpec, ToolPolicy


def _node(name: str, *, use_web_search: bool = False) -> AgentNodeSpec:
    return AgentNodeSpec(
        name=name,
        stage="test",
        role="tester",
        description=f"node {name}",
        prompt_template=f"Prompt for {name}",
        tool_policy=ToolPolicy(use_web_search=use_web_search),
        input_artifacts=[],
        output_artifacts=[],
        downstream_candidates=[],
    )


def test_responses_agent_executor_builds_request_from_node_spec():
    node = _node("news_agent", use_web_search=True)
    executor = ResponsesAgentExecutor(
        request_builder=build_responses_request,
        runtime_config_overrides={"default_model": "gpt-5.4", "web_model": "gpt-5.4-mini"},
    )

    result = executor.preview(node=node, user_input="Find material recent news.")

    assert result["executor_type"] == "responses_agent"
    assert result["request"]["model"] == "gpt-5.4-mini"
    assert result["request"]["instructions"] == "Prompt for news_agent"
    assert result["request"]["input"] == "Find material recent news."
    assert result["request"]["tools"][0]["type"] == "web_search"



def test_deterministic_executor_returns_callable_payload():
    node = _node("historical_financials_engine")

    def engine(context: dict) -> dict:
        return {"revenue": 100, "context_seen": context["ticker"]}

    executor = DeterministicExecutor(engine=engine)
    result = executor.run(node=node, context={"ticker": "CUV"})

    assert result["executor_type"] == "deterministic"
    assert result["node_name"] == "historical_financials_engine"
    assert result["payload"] == {"revenue": 100, "context_seen": "CUV"}



def test_hybrid_executor_combines_deterministic_payload_with_llm_request():
    node = _node("valuation_agent")

    def deterministic_stage(context: dict) -> dict:
        return {"dcf_value": 12.5, "peer_multiple": 18.0}

    executor = HybridExecutor(
        deterministic_engine=deterministic_stage,
        request_builder=build_responses_request,
        runtime_config_overrides={"default_model": "gpt-5.4", "web_model": "gpt-5.4-mini"},
    )

    result = executor.preview(node=node, user_input="Interpret the valuation outputs.", context={"ticker": "CUV"})

    assert result["executor_type"] == "hybrid"
    assert result["deterministic_payload"] == {"dcf_value": 12.5, "peer_multiple": 18.0}
    assert "Interpret the valuation outputs." in result["request"]["input"]
    assert '"dcf_value": 12.5' in result["request"]["input"]
    assert result["request"]["instructions"] == "Prompt for valuation_agent"
