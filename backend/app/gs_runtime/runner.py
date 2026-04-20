from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Protocol, Type

from pydantic import BaseModel

from backend.app.runtime_core import ArtifactRecord, LocalArtifactStore, WorkflowRun, WorkflowRunState

from .artifact_store import RunArtifactStore
from .calculators import build_relative_valuation, build_scenario_valuation, calculate_market_profile, filter_peer_candidates
from .contracts import (
    CatalystsRisksPacket,
    CitationVerificationPacket,
    EvidencePacket,
    ForecastPacket,
    GSReport,
    HeaderBlock,
    IndustryPacket,
    MarketDataPacket,
    RedTeamPacket,
    ReportSection,
    ReportSectionId,
    SectionDraft,
    ThesisPacket,
    VerificationSummary,
)
from .openai_executor import OpenAIResponsesExecutor
from .prompt_registry import load_agent_prompt_registry
from .report_markdown import render_report_markdown
from .schemas import ResearchRunRequest, ResponsesRuntimeConfig
from .workflow import build_workflow_graph


class AgentExecutorProtocol(Protocol):
    def run_agent(
        self,
        agent_name: str,
        *,
        run_request: ResearchRunRequest,
        context: Dict[str, Any],
        response_schema: Type[BaseModel],
        prompt_spec: Any,
    ) -> Any:
        ...


@dataclass
class RunResult:
    run_dir: Path
    report: GSReport
    verification: VerificationSummary


SECTION_TITLES = {
    ReportSectionId.HEADER: "Header block",
    ReportSectionId.INVESTMENT_THESIS: "Investment thesis",
    ReportSectionId.BUSINESS_DESCRIPTION: "Business description",
    ReportSectionId.INDUSTRY_COMPETITION: "Industry and competitive position",
    ReportSectionId.FINANCIAL_ANALYSIS: "Financial analysis",
    ReportSectionId.FORECASTS: "Forecasts",
    ReportSectionId.VALUATION: "Valuation",
    ReportSectionId.CATALYSTS: "Catalysts",
    ReportSectionId.RISKS: "Risks",
    ReportSectionId.ESG_GOVERNANCE: "ESG and governance",
    ReportSectionId.APPENDIX: "Appendix",
}


class GSResearchRunner:
    def __init__(
        self,
        artifact_root: str | Path,
        agent_executor: AgentExecutorProtocol | None = None,
        runtime_config: ResponsesRuntimeConfig | None = None,
    ):
        self.runtime_config = runtime_config or ResponsesRuntimeConfig()
        self.store = RunArtifactStore(artifact_root)
        self.registry = load_agent_prompt_registry()
        self.agent_executor = agent_executor or OpenAIResponsesExecutor(runtime_config=self.runtime_config)
        self.workflow_graph = build_workflow_graph()

    def _execute(
        self,
        agent_name: str,
        *,
        run_request: ResearchRunRequest,
        context: Dict[str, Any],
        response_schema: Type[BaseModel],
        run_dir: Path,
        artifact_name: str,
    ) -> BaseModel:
        result = self.agent_executor.run_agent(
            agent_name,
            run_request=run_request,
            context=context,
            response_schema=response_schema,
            prompt_spec=self.registry[agent_name],
        )
        if isinstance(result, BaseModel):
            parsed = result
            raw_text = result.model_dump_json(indent=2)
            raw_payload = result.model_dump()
        else:
            parsed = result.parsed
            raw_text = result.response_text
            raw_payload = result.response_payload
        self.store.write_json(run_dir / "artifacts" / artifact_name, parsed.model_dump(mode="json"))
        self.store.write_text(run_dir / "raw" / f"{agent_name}.json", raw_text)
        if raw_payload:
            self.store.write_json(run_dir / "raw" / f"{agent_name}.payload.json", raw_payload)
        return parsed

    def _init_runtime_state(self, *, run_request: ResearchRunRequest, run_dir: Path) -> WorkflowRunState:
        workflow_run = WorkflowRun(run_id=run_dir.name, workflow_name=run_request.focus)
        return WorkflowRunState.initialize(graph=self.workflow_graph, run=workflow_run)

    def _require_ready(self, state: WorkflowRunState, node_name: str) -> None:
        ready = {item.node_name for item in state.ready_queue()}
        if node_name not in ready:
            raise ValueError(f"{node_name} is not ready; current ready nodes: {sorted(ready)}")
        state.mark_running(node_name)

    def _record_runtime_artifact(
        self,
        *,
        state: WorkflowRunState,
        node_name: str,
        artifact_type: str,
        relative_path: str,
        payload: dict | None = None,
    ) -> None:
        state.record_artifact(
            ArtifactRecord(
                artifact_id=f"{state.run.run_id}-{artifact_type}",
                run_id=state.run.run_id,
                node_name=node_name,
                artifact_type=artifact_type,
                path=relative_path,
                status="validated",
                metadata=payload or {},
            )
        )
        state.mark_completed(node_name)
        state.refresh_ready_queue()

    def _write_runtime_manifest(self, *, run_dir: Path, state: WorkflowRunState) -> None:
        runtime_store = LocalArtifactStore(run_dir / "runtime_core")
        runtime_store.write_manifest(run=state.run, artifacts=state.artifacts)

    def run(self, run_request: ResearchRunRequest) -> RunResult:
        run_dir = self.store.create_run_dir(run_request.ticker)
        self.store.write_json(run_dir / "request.json", run_request.model_dump())
        runtime_state = self._init_runtime_state(run_request=run_request, run_dir=run_dir)

        self._require_ready(runtime_state, "filings_agent")
        filings = self._execute("filings_agent", run_request=run_request, context={}, response_schema=EvidencePacket, run_dir=run_dir, artifact_name="filings.json")
        self._record_runtime_artifact(state=runtime_state, node_name="filings_agent", artifact_type="filings_packet", relative_path="artifacts/filings.json")

        self._require_ready(runtime_state, "market_data_agent")
        market_data = self._execute("market_data_agent", run_request=run_request, context={"filings_summary": filings.summary}, response_schema=MarketDataPacket, run_dir=run_dir, artifact_name="market_data.json")
        self._record_runtime_artifact(state=runtime_state, node_name="market_data_agent", artifact_type="market_data_packet", relative_path="artifacts/market_data.json")

        self._require_ready(runtime_state, "news_sentiment_agent")
        news = self._execute("news_sentiment_agent", run_request=run_request, context={"filings_summary": filings.summary}, response_schema=EvidencePacket, run_dir=run_dir, artifact_name="news.json")
        self._record_runtime_artifact(state=runtime_state, node_name="news_sentiment_agent", artifact_type="news_packet", relative_path="artifacts/news.json")

        self._require_ready(runtime_state, "industry_agent")
        industry = self._execute("industry_agent", run_request=run_request, context={"filings_summary": filings.summary, "news_summary": news.summary}, response_schema=IndustryPacket, run_dir=run_dir, artifact_name="industry.json")
        self._record_runtime_artifact(state=runtime_state, node_name="industry_agent", artifact_type="industry_packet", relative_path="artifacts/industry.json")

        market_profile = calculate_market_profile(
            last_close=market_data.last_close,
            shares_outstanding=market_data.shares_outstanding,
            cash=market_data.cash,
            debt=market_data.debt,
            revenue_ttm=market_data.revenue_ttm,
            ebitda_ttm=market_data.ebitda_ttm,
            net_income_ttm=market_data.net_income_ttm,
            fcf=market_data.fcf,
            dividend_yield=market_data.dividend_yield,
        )
        peers = filter_peer_candidates(
            company_market_cap=market_profile.market_cap,
            company_business_model=industry.summary,
            candidates=[*market_data.peer_candidates, *industry.peer_candidates],
        )
        relative = build_relative_valuation(company_profile=market_profile, peers=peers)
        self.store.write_json(run_dir / "artifacts" / "derived_market_profile.json", market_profile.model_dump())
        self.store.write_json(run_dir / "artifacts" / "relative_valuation.json", relative.model_dump())
        self._record_runtime_artifact(state=runtime_state, node_name="market_data_agent", artifact_type="market_profile_packet", relative_path="artifacts/derived_market_profile.json")
        self._record_runtime_artifact(state=runtime_state, node_name="market_data_agent", artifact_type="relative_valuation_packet", relative_path="artifacts/relative_valuation.json")

        self._require_ready(runtime_state, "business_model_agent")
        business = self._execute("business_model_agent", run_request=run_request, context={"filings": filings.model_dump(), "industry": industry.model_dump()}, response_schema=SectionDraft, run_dir=run_dir, artifact_name="business_model.json")
        self._record_runtime_artifact(state=runtime_state, node_name="business_model_agent", artifact_type="business_model_section", relative_path="artifacts/business_model.json")

        self._require_ready(runtime_state, "industry_analysis_agent")
        industry_analysis = self._execute("industry_analysis_agent", run_request=run_request, context={"industry": industry.model_dump(), "relative_valuation": relative.model_dump()}, response_schema=SectionDraft, run_dir=run_dir, artifact_name="industry_analysis.json")
        self._record_runtime_artifact(state=runtime_state, node_name="industry_analysis_agent", artifact_type="industry_analysis_section", relative_path="artifacts/industry_analysis.json")

        self._require_ready(runtime_state, "historical_financials_agent")
        historical = self._execute("historical_financials_agent", run_request=run_request, context={"market_profile": market_profile.model_dump(), "filings": filings.model_dump()}, response_schema=SectionDraft, run_dir=run_dir, artifact_name="historical_financials.json")
        self._record_runtime_artifact(state=runtime_state, node_name="historical_financials_agent", artifact_type="historical_financials_section", relative_path="artifacts/historical_financials.json")

        self._require_ready(runtime_state, "forecast_agent")
        forecast = self._execute("forecast_agent", run_request=run_request, context={"market_profile": market_profile.model_dump(), "filings": filings.model_dump(), "industry": industry.model_dump(), "news": news.model_dump()}, response_schema=ForecastPacket, run_dir=run_dir, artifact_name="forecast.json")
        self._record_runtime_artifact(state=runtime_state, node_name="forecast_agent", artifact_type="forecast_packet", relative_path="artifacts/forecast.json")

        scenario_valuation = build_scenario_valuation(
            company_profile=market_profile,
            forecast_base=forecast.base_case,
            forecast_bull=forecast.bull_case,
            forecast_bear=forecast.bear_case,
            relative_value_per_share=relative.implied_value_per_share,
        )
        self.store.write_json(run_dir / "artifacts" / "scenario_valuation.json", scenario_valuation.model_dump())
        self._record_runtime_artifact(state=runtime_state, node_name="forecast_agent", artifact_type="scenario_valuation_packet", relative_path="artifacts/scenario_valuation.json")

        self._require_ready(runtime_state, "valuation_agent")
        valuation = self._execute("valuation_agent", run_request=run_request, context={"market_profile": market_profile.model_dump(), "relative_valuation": relative.model_dump(), "scenario_valuation": scenario_valuation.model_dump()}, response_schema=SectionDraft, run_dir=run_dir, artifact_name="valuation.json")
        self._record_runtime_artifact(state=runtime_state, node_name="valuation_agent", artifact_type="valuation_section", relative_path="artifacts/valuation.json")

        self._require_ready(runtime_state, "catalysts_risks_agent")
        catalysts_risks = self._execute("catalysts_risks_agent", run_request=run_request, context={"news": news.model_dump(), "industry": industry.model_dump(), "forecast": forecast.model_dump()}, response_schema=CatalystsRisksPacket, run_dir=run_dir, artifact_name="catalysts_risks.json")
        self._record_runtime_artifact(state=runtime_state, node_name="catalysts_risks_agent", artifact_type="catalysts_risks_packet", relative_path="artifacts/catalysts_risks.json")

        self._require_ready(runtime_state, "thesis_agent")
        thesis = self._execute("thesis_agent", run_request=run_request, context={"business": business.model_dump(), "historical": historical.model_dump(), "valuation": valuation.model_dump(), "scenario_valuation": scenario_valuation.model_dump(), "catalysts_risks": catalysts_risks.model_dump()}, response_schema=ThesisPacket, run_dir=run_dir, artifact_name="thesis.json")
        self._record_runtime_artifact(state=runtime_state, node_name="thesis_agent", artifact_type="thesis_packet", relative_path="artifacts/thesis.json")

        header = HeaderBlock(
            ticker=run_request.ticker,
            company_name=run_request.company_name,
            exchange=run_request.exchange,
            rating=thesis.rating,
            price_target=scenario_valuation.weighted_value_per_share,
            implied_return_pct=scenario_valuation.implied_upside_pct,
            last_close=market_profile.last_close,
            market_cap=round(market_profile.market_cap, 2),
            enterprise_value=round(market_profile.enterprise_value, 2),
            dividend_yield=market_profile.dividend_yield,
            pe_fy1=(scenario_valuation.weighted_value_per_share / market_data.eps_fy1) if market_data.eps_fy1 else None,
            pe_fy2=(scenario_valuation.weighted_value_per_share / market_data.eps_fy2) if market_data.eps_fy2 else None,
            consensus_price_target=market_data.consensus_price_target,
            generated_at=datetime.now().isoformat(timespec="seconds"),
        )
        self.store.write_json(run_dir / "artifacts" / "header.json", header.model_dump())
        self._record_runtime_artifact(state=runtime_state, node_name="thesis_agent", artifact_type="header_packet", relative_path="artifacts/header.json")

        appendix_lines = [
            "### Source list",
            *[f"- {item.url}" for item in filings.items],
            *[f"- {item.url}" for item in market_data.sources],
            *[f"- {item.url}" for item in news.items],
            *[f"- {item.url}" for item in industry.sources],
            "",
            "### Relative valuation peer set",
            *[f"- {peer.ticker}: score={peer.match_score:.2f}, ev/revenue={peer.ev_to_revenue}, pe={peer.pe_fy1}" for peer in peers],
            "",
            "### Scenario valuation",
            *[f"- {item.name}: {item.implied_value_per_share:.2f} ({int(item.probability * 100)}%)" for item in scenario_valuation.scenarios],
        ]
        esg_markdown = "No material ESG-specific alpha or governance red flag was established from the current evidence pack. Governance still needs deeper remuneration and board-process review."
        forecast_markdown = "\n\n".join([
            forecast.narrative,
            f"Base case revenue growth {forecast.base_case.revenue_growth:.0%}, bull {forecast.bull_case.revenue_growth:.0%}, bear {forecast.bear_case.revenue_growth:.0%}.",
            f"Weighted scenario value per share: {scenario_valuation.weighted_value_per_share:.2f}.",
        ])
        header_markdown = "\n".join([
            f"- Ticker: {header.ticker}",
            f"- Rating: {header.rating}",
            f"- Price target: {header.price_target:.2f}",
            f"- Implied return: {header.implied_return_pct:.1f}%",
            f"- Last close: {header.last_close:.3f}",
            f"- Market cap: {header.market_cap:,.0f}",
            f"- Enterprise value: {header.enterprise_value:,.0f}",
        ])
        sections = [
            ReportSection(section_id=ReportSectionId.HEADER, title=SECTION_TITLES[ReportSectionId.HEADER], content_markdown=header_markdown, citations=[source.url for source in market_data.sources]),
            ReportSection(section_id=ReportSectionId.INVESTMENT_THESIS, title=SECTION_TITLES[ReportSectionId.INVESTMENT_THESIS], content_markdown=thesis.section_markdown, citations=thesis.citations),
            ReportSection(section_id=ReportSectionId.BUSINESS_DESCRIPTION, title=SECTION_TITLES[ReportSectionId.BUSINESS_DESCRIPTION], content_markdown=business.section_markdown, citations=business.citations),
            ReportSection(section_id=ReportSectionId.INDUSTRY_COMPETITION, title=SECTION_TITLES[ReportSectionId.INDUSTRY_COMPETITION], content_markdown=industry_analysis.section_markdown, citations=industry_analysis.citations),
            ReportSection(section_id=ReportSectionId.FINANCIAL_ANALYSIS, title=SECTION_TITLES[ReportSectionId.FINANCIAL_ANALYSIS], content_markdown=historical.section_markdown, citations=historical.citations),
            ReportSection(section_id=ReportSectionId.FORECASTS, title=SECTION_TITLES[ReportSectionId.FORECASTS], content_markdown=forecast_markdown, citations=forecast.citations),
            ReportSection(section_id=ReportSectionId.VALUATION, title=SECTION_TITLES[ReportSectionId.VALUATION], content_markdown=valuation.section_markdown, citations=valuation.citations),
            ReportSection(section_id=ReportSectionId.CATALYSTS, title=SECTION_TITLES[ReportSectionId.CATALYSTS], content_markdown=catalysts_risks.catalysts_markdown, citations=catalysts_risks.citations),
            ReportSection(section_id=ReportSectionId.RISKS, title=SECTION_TITLES[ReportSectionId.RISKS], content_markdown=catalysts_risks.risks_markdown, citations=catalysts_risks.citations),
            ReportSection(section_id=ReportSectionId.ESG_GOVERNANCE, title=SECTION_TITLES[ReportSectionId.ESG_GOVERNANCE], content_markdown=esg_markdown, citations=[]),
            ReportSection(section_id=ReportSectionId.APPENDIX, title=SECTION_TITLES[ReportSectionId.APPENDIX], content_markdown="\n".join(appendix_lines), citations=[]),
        ]

        self._require_ready(runtime_state, "assembly_agent")
        self._execute("assembly_agent", run_request=run_request, context={"header": header.model_dump(), "sections": [section.model_dump() for section in sections]}, response_schema=EvidencePacket, run_dir=run_dir, artifact_name="assembly.json")
        self._record_runtime_artifact(state=runtime_state, node_name="assembly_agent", artifact_type="assembled_report_packet", relative_path="artifacts/assembly.json")

        self._require_ready(runtime_state, "citation_verifier")
        citation = self._execute("citation_verifier", run_request=run_request, context={"sections": [section.model_dump() for section in sections]}, response_schema=CitationVerificationPacket, run_dir=run_dir, artifact_name="citation_verification.json")
        self._record_runtime_artifact(state=runtime_state, node_name="citation_verifier", artifact_type="citation_verification_packet", relative_path="artifacts/citation_verification.json")

        self._require_ready(runtime_state, "red_team_agent")
        red_team = self._execute("red_team_agent", run_request=run_request, context={"header": header.model_dump(), "sections": [section.model_dump() for section in sections]}, response_schema=RedTeamPacket, run_dir=run_dir, artifact_name="red_team.json")
        self._record_runtime_artifact(state=runtime_state, node_name="red_team_agent", artifact_type="red_team_packet", relative_path="artifacts/red_team.json")

        consistency_issues = []
        if header.rating not in sections[1].content_markdown:
            consistency_issues.append("investment thesis markdown does not mention header rating")
        if header.price_target <= 0:
            consistency_issues.append("price target must be positive")

        self._require_ready(runtime_state, "consistency_checker")
        consistency_payload = {"passed": not consistency_issues, "issues": consistency_issues}
        self.store.write_json(run_dir / "artifacts" / "consistency_verification.json", consistency_payload)
        self._record_runtime_artifact(state=runtime_state, node_name="consistency_checker", artifact_type="consistency_verification_packet", relative_path="artifacts/consistency_verification.json")

        verification = VerificationSummary(
            citation_passed=citation.passed,
            consistency_passed=not consistency_issues,
            red_team_summary=red_team.counter_case,
            open_questions=red_team.open_questions,
            unsupported_claims=citation.unsupported_claims + consistency_issues,
        )
        report = GSReport(
            header=header,
            sections=sections,
            verification_summary=verification,
            artifact_index={
                "run_dir": str(run_dir),
                "artifacts": [
                    "filings.json",
                    "market_data.json",
                    "news.json",
                    "industry.json",
                    "derived_market_profile.json",
                    "relative_valuation.json",
                    "forecast.json",
                    "scenario_valuation.json",
                    "final_report.json",
                    "final_report.md",
                ],
            },
        )
        self.store.write_json(run_dir / "final_report.json", report.model_dump(mode="json"))
        self.store.write_text(run_dir / "final_report.md", render_report_markdown(report))
        self._write_runtime_manifest(run_dir=run_dir, state=runtime_state)
        return RunResult(run_dir=run_dir, report=report, verification=verification)
