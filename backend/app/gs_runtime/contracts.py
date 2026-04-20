from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ReportSectionId(str, Enum):
    HEADER = 'header'
    INVESTMENT_THESIS = 'investment_thesis'
    BUSINESS_DESCRIPTION = 'business_description'
    INDUSTRY_COMPETITION = 'industry_competition'
    FINANCIAL_ANALYSIS = 'financial_analysis'
    FORECASTS = 'forecasts'
    VALUATION = 'valuation'
    CATALYSTS = 'catalysts'
    RISKS = 'risks'
    ESG_GOVERNANCE = 'esg_governance'
    APPENDIX = 'appendix'


class SourceItem(BaseModel):
    title: str
    url: str
    publisher: Optional[str] = None
    published_at: Optional[str] = None
    source_type: str
    snippet: str


class EvidencePacket(BaseModel):
    summary: str
    items: List[SourceItem] = Field(default_factory=list)


class PeerCandidate(BaseModel):
    ticker: str
    name: Optional[str] = None
    region: Optional[str] = None
    market_cap: Optional[float] = None
    business_model: str = ''
    ev_to_revenue: Optional[float] = None
    pe_fy1: Optional[float] = None


class MarketDataPacket(BaseModel):
    currency: str = 'AUD'
    last_close: float
    shares_outstanding: float
    cash: Optional[float] = None
    debt: Optional[float] = None
    revenue_ttm: Optional[float] = None
    ebitda_ttm: Optional[float] = None
    net_income_ttm: Optional[float] = None
    eps_fy1: Optional[float] = None
    eps_fy2: Optional[float] = None
    fcf: Optional[float] = None
    dividend_yield: Optional[float] = None
    consensus_price_target: Optional[float] = None
    consensus_eps_fy1: Optional[float] = None
    consensus_eps_fy2: Optional[float] = None
    peer_candidates: List[PeerCandidate] = Field(default_factory=list)
    sources: List[SourceItem] = Field(default_factory=list)


class IndustryPacket(BaseModel):
    summary: str
    market_structure: str
    peer_candidates: List[PeerCandidate] = Field(default_factory=list)
    sources: List[SourceItem] = Field(default_factory=list)


class SectionDraft(BaseModel):
    section_markdown: str
    key_points: List[str] = Field(default_factory=list)
    citations: List[str] = Field(default_factory=list)


class ScenarioAssumptions(BaseModel):
    revenue_growth: float
    ebit_margin: float
    fcf_conversion: float


class ForecastPacket(BaseModel):
    base_case: ScenarioAssumptions
    bull_case: ScenarioAssumptions
    bear_case: ScenarioAssumptions
    narrative: str
    citations: List[str] = Field(default_factory=list)


class CatalystItem(BaseModel):
    name: str
    timing: str
    probability: float
    per_share_impact: float


class RiskItem(BaseModel):
    name: str
    probability: float
    per_share_impact: float


class CatalystsRisksPacket(BaseModel):
    catalysts_markdown: str
    risks_markdown: str
    catalysts: List[CatalystItem] = Field(default_factory=list)
    risks: List[RiskItem] = Field(default_factory=list)
    citations: List[str] = Field(default_factory=list)


class ThesisPacket(BaseModel):
    rating: Literal['Buy', 'Hold', 'Sell']
    variant_view: str
    why_now: str
    section_markdown: str
    citations: List[str] = Field(default_factory=list)


class CitationVerificationPacket(BaseModel):
    passed: bool
    unsupported_claims: List[str] = Field(default_factory=list)
    notes: str = ''


class RedTeamPacket(BaseModel):
    counter_case: str
    open_questions: List[str] = Field(default_factory=list)


class MarketProfile(BaseModel):
    last_close: float
    shares_outstanding: float
    market_cap: float
    cash: float = 0.0
    debt: float = 0.0
    enterprise_value: float
    revenue_ttm: Optional[float] = None
    ebitda_ttm: Optional[float] = None
    net_income_ttm: Optional[float] = None
    fcf: Optional[float] = None
    dividend_yield: Optional[float] = None
    ev_to_revenue: Optional[float] = None
    ev_to_ebitda: Optional[float] = None
    pe_trailing: Optional[float] = None
    fcf_yield: Optional[float] = None


class PeerRecord(BaseModel):
    ticker: str
    region: Optional[str] = None
    market_cap: Optional[float] = None
    business_model: str = ''
    ev_to_revenue: Optional[float] = None
    pe_fy1: Optional[float] = None
    match_score: float = 0.0


class RelativeValuation(BaseModel):
    selected_peer_count: int
    median_ev_to_revenue: Optional[float] = None
    median_pe_fy1: Optional[float] = None
    implied_value_per_share: Optional[float] = None
    methodology_notes: str
    peers: List[PeerRecord] = Field(default_factory=list)


class ScenarioValue(BaseModel):
    name: str
    probability: float
    implied_value_per_share: float


class ScenarioValuation(BaseModel):
    current_price: float
    weighted_value_per_share: float
    implied_upside_pct: float
    scenarios: List[ScenarioValue]


class HeaderBlock(BaseModel):
    ticker: str
    company_name: str
    exchange: Optional[str] = None
    rating: Literal['Buy', 'Hold', 'Sell']
    price_target: float
    implied_return_pct: float
    last_close: float
    market_cap: float
    enterprise_value: float
    dividend_yield: Optional[float] = None
    pe_fy1: Optional[float] = None
    pe_fy2: Optional[float] = None
    consensus_price_target: Optional[float] = None
    analyst_id: str = 'Azimuth GS Research Runtime'
    generated_at: str


class ReportSection(BaseModel):
    section_id: ReportSectionId
    title: str
    content_markdown: str
    citations: List[str] = Field(default_factory=list)


class VerificationSummary(BaseModel):
    citation_passed: bool
    consistency_passed: bool
    red_team_summary: str
    open_questions: List[str] = Field(default_factory=list)
    unsupported_claims: List[str] = Field(default_factory=list)


class GSReport(BaseModel):
    header: HeaderBlock
    sections: List[ReportSection]
    verification_summary: VerificationSummary
    artifact_index: Dict[str, Any] = Field(default_factory=dict)
