from backend.app.gs_runtime import REQUIRED_AGENT_NAMES, GSResearchOrchestrator, build_responses_request, load_agent_prompt_registry
from backend.app.gs_runtime.schemas import ResearchRunRequest, ResponsesRuntimeConfig


def test_prompt_registry_loads_required_agents():
    registry = load_agent_prompt_registry()
    assert REQUIRED_AGENT_NAMES.issubset(set(registry))


def test_prompt_registry_has_no_hermes_specific_persona_pollution():
    registry = load_agent_prompt_registry()
    for spec in registry.values():
        assert 'Hermes' not in spec.system_prompt
        assert 'Daniel' not in spec.system_prompt


def test_web_enabled_agents_use_web_model_and_tools():
    registry = load_agent_prompt_registry()
    spec = registry['news_sentiment_agent']
    request = build_responses_request(spec=spec, user_input='Find recent material news.', runtime_config=ResponsesRuntimeConfig())
    assert request['model'] == 'gpt-5.4-mini'
    tool_types = [tool['type'] for tool in request['tools']]
    assert 'web_search' in tool_types
    assert 'web_browse' in tool_types


def test_preview_builds_general_run_shape():
    orchestrator = GSResearchOrchestrator()
    preview = orchestrator.preview_run(ResearchRunRequest(ticker='CUV', company_name='CLINUVEL PHARMACEUTICALS LIMITED', exchange='ASX'))
    assert preview.ticker == 'CUV'
    assert len(preview.agent_requests) == 15
    assert preview.agent_requests[0].agent_name == 'filings_agent'
