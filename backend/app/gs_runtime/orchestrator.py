from __future__ import annotations

from pathlib import Path
from typing import List

from .openai_executor import OpenAIResponsesExecutor
from .prompt_registry import load_agent_prompt_registry
from .responses_runtime import build_responses_request
from .runner import GSResearchRunner
from .schemas import AgentExecutionPreview, AgentRequestPreview, ResearchRunPreview, ResearchRunRequest, ResponsesRuntimeConfig


class GSResearchOrchestrator:
    def __init__(self, runtime_config: ResponsesRuntimeConfig | None = None, artifact_root: str | Path | None = None):
        self.runtime_config = runtime_config or ResponsesRuntimeConfig()
        self.registry = load_agent_prompt_registry()
        self.artifact_root = Path(artifact_root) if artifact_root is not None else Path(__file__).resolve().parents[3] / 'runs'

    def preview_run(self, run_request: ResearchRunRequest) -> ResearchRunPreview:
        ordered_agents: List[str] = [
            'filings_agent', 'market_data_agent', 'news_sentiment_agent', 'industry_agent',
            'business_model_agent', 'industry_analysis_agent', 'historical_financials_agent', 'forecast_agent',
            'valuation_agent', 'catalysts_risks_agent', 'thesis_agent', 'assembly_agent',
            'citation_verifier', 'consistency_checker', 'red_team_agent',
        ]
        previews: List[AgentRequestPreview] = []
        for agent_name in ordered_agents:
            spec = self.registry[agent_name]
            previews.append(AgentRequestPreview(agent_name=agent_name, request=build_responses_request(spec=spec, user_input=f'Ticker: {run_request.ticker}', runtime_config=self.runtime_config)))
        return ResearchRunPreview(ticker=run_request.ticker, company_name=run_request.company_name, agent_requests=previews)

    def run(self, run_request: ResearchRunRequest) -> AgentExecutionPreview:
        runner = GSResearchRunner(artifact_root=self.artifact_root, agent_executor=OpenAIResponsesExecutor(runtime_config=self.runtime_config), runtime_config=self.runtime_config)
        result = runner.run(run_request)
        return AgentExecutionPreview(run_dir=str(result.run_dir), final_report_path=str(result.run_dir / 'final_report.json'), final_markdown_path=str(result.run_dir / 'final_report.md'))
