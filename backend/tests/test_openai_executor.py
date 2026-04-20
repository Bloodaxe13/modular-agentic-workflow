from backend.app.gs_runtime.openai_executor import _extract_response_text
from backend.app.gs_runtime.schemas import ResponsesRuntimeConfig


def test_runtime_config_uses_conservative_max_output_tokens():
    config = ResponsesRuntimeConfig()
    assert config.max_output_tokens >= 12000


def test_extract_response_text_prefers_output_text_when_present():
    payload = {
        'status': 'completed',
        'output': [],
    }
    assert _extract_response_text('filings_agent', payload=payload, output_text='{"summary":"ok","items":[]}') == '{"summary":"ok","items":[]}'


def test_extract_response_text_raises_clear_error_on_incomplete_empty_response():
    payload = {
        'status': 'incomplete',
        'incomplete_details': {'reason': 'max_output_tokens'},
        'output': [],
    }
    try:
        _extract_response_text('industry_agent', payload=payload, output_text='')
    except ValueError as exc:
        assert 'industry_agent' in str(exc)
        assert 'max_output_tokens' in str(exc)
    else:
        raise AssertionError('Expected incomplete empty response to raise ValueError')
