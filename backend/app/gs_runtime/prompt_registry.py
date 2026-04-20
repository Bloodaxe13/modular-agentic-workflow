from __future__ import annotations

from pathlib import Path
from typing import Dict
import yaml

from .schemas import AgentPromptSpec

REQUIRED_AGENT_NAMES = {
    "filings_agent",
    "market_data_agent",
    "news_sentiment_agent",
    "industry_agent",
    "business_model_agent",
    "industry_analysis_agent",
    "historical_financials_agent",
    "forecast_agent",
    "valuation_agent",
    "catalysts_risks_agent",
    "thesis_agent",
    "assembly_agent",
    "citation_verifier",
    "consistency_checker",
    "red_team_agent",
}


def _default_registry_path() -> Path:
    return Path(__file__).resolve().parents[2] / 'prompts' / 'gs_quality_agent_prompts.yaml'


def load_agent_prompt_registry(path: str | Path | None = None) -> Dict[str, AgentPromptSpec]:
    registry_path = Path(path) if path is not None else _default_registry_path()
    payload = yaml.safe_load(registry_path.read_text(encoding='utf-8'))
    agents = payload.get('agents', [])
    registry: Dict[str, AgentPromptSpec] = {}
    for item in agents:
        spec = AgentPromptSpec.model_validate(item)
        if spec.name in registry:
            raise ValueError(f'duplicate agent prompt name: {spec.name}')
        registry[spec.name] = spec
    missing = REQUIRED_AGENT_NAMES - set(registry)
    if missing:
        raise ValueError(f'missing required agent prompts: {sorted(missing)}')
    return registry
