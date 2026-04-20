from __future__ import annotations

from statistics import median
from typing import Iterable, List

from .contracts import MarketProfile, PeerCandidate, PeerRecord, RelativeValuation, ScenarioAssumptions, ScenarioValue, ScenarioValuation

STOPWORDS = {'and', 'the', 'with', 'for', 'company', 'business', 'healthcare'}


def calculate_market_profile(*, last_close: float, shares_outstanding: float, cash: float | None, debt: float | None, revenue_ttm: float | None, ebitda_ttm: float | None, net_income_ttm: float | None, fcf: float | None, dividend_yield: float | None) -> MarketProfile:
    market_cap = float(last_close) * float(shares_outstanding)
    cash_value = float(cash or 0.0)
    debt_value = float(debt or 0.0)
    enterprise_value = market_cap + debt_value - cash_value
    ev_to_revenue = enterprise_value / revenue_ttm if revenue_ttm else None
    ev_to_ebitda = enterprise_value / ebitda_ttm if ebitda_ttm else None
    pe_trailing = market_cap / net_income_ttm if net_income_ttm else None
    fcf_yield = (fcf / market_cap) if (fcf and market_cap) else None
    return MarketProfile(
        last_close=last_close,
        shares_outstanding=shares_outstanding,
        market_cap=market_cap,
        cash=cash_value,
        debt=debt_value,
        enterprise_value=enterprise_value,
        revenue_ttm=revenue_ttm,
        ebitda_ttm=ebitda_ttm,
        net_income_ttm=net_income_ttm,
        fcf=fcf,
        dividend_yield=dividend_yield,
        ev_to_revenue=ev_to_revenue,
        ev_to_ebitda=ev_to_ebitda,
        pe_trailing=pe_trailing,
        fcf_yield=fcf_yield,
    )


def _tokenize(text: str) -> set[str]:
    cleaned = ''.join(ch.lower() if ch.isalnum() else ' ' for ch in (text or ''))
    return {token for token in cleaned.split() if token and token not in STOPWORDS}


def filter_peer_candidates(*, company_market_cap: float, company_business_model: str, candidates: Iterable[PeerCandidate | dict]) -> List[PeerRecord]:
    company_tokens = _tokenize(company_business_model)
    records: List[PeerRecord] = []
    for raw in candidates:
        candidate = raw if isinstance(raw, PeerCandidate) else PeerCandidate.model_validate(raw)
        if candidate.market_cap is None or candidate.market_cap <= 0:
            continue
        size_ratio = candidate.market_cap / company_market_cap if company_market_cap else 0.0
        if not 0.2 <= size_ratio <= 10.0:
            continue
        tokens = _tokenize(candidate.business_model)
        overlap = len(company_tokens & tokens)
        if overlap == 0:
            continue
        score = overlap + (1.0 / (1.0 + abs(size_ratio - 1.0)))
        records.append(PeerRecord(
            ticker=candidate.ticker,
            region=candidate.region,
            market_cap=candidate.market_cap,
            business_model=candidate.business_model,
            ev_to_revenue=candidate.ev_to_revenue,
            pe_fy1=candidate.pe_fy1,
            match_score=round(score, 4),
        ))
    return sorted(records, key=lambda item: (-item.match_score, abs((item.market_cap or 0.0) - company_market_cap)))[:6]


def build_relative_valuation(*, company_profile: MarketProfile, peers: Iterable[PeerRecord]) -> RelativeValuation:
    peer_list = list(peers)
    ev_rev_values = [peer.ev_to_revenue for peer in peer_list if peer.ev_to_revenue]
    pe_values = [peer.pe_fy1 for peer in peer_list if peer.pe_fy1]
    implied_values: List[float] = []
    median_ev_to_revenue = median(ev_rev_values) if ev_rev_values else None
    median_pe = median(pe_values) if pe_values else None
    if median_ev_to_revenue is not None and company_profile.revenue_ttm:
        equity_value = (median_ev_to_revenue * company_profile.revenue_ttm) - company_profile.debt + company_profile.cash
        implied_values.append(equity_value / company_profile.shares_outstanding)
    if median_pe is not None and company_profile.net_income_ttm:
        equity_value = median_pe * company_profile.net_income_ttm
        implied_values.append(equity_value / company_profile.shares_outstanding)
    implied_value_per_share = sum(implied_values) / len(implied_values) if implied_values else None
    notes = 'Relative valuation uses the median of filtered peer EV/revenue and P/E where available.'
    return RelativeValuation(
        selected_peer_count=len(peer_list),
        median_ev_to_revenue=median_ev_to_revenue,
        median_pe_fy1=median_pe,
        implied_value_per_share=implied_value_per_share,
        methodology_notes=notes,
        peers=peer_list,
    )


def build_scenario_valuation(*, company_profile: MarketProfile, forecast_base: ScenarioAssumptions, forecast_bull: ScenarioAssumptions, forecast_bear: ScenarioAssumptions, relative_value_per_share: float | None) -> ScenarioValuation:
    anchor = relative_value_per_share or company_profile.last_close
    base = max(anchor, company_profile.last_close * (1 + forecast_base.revenue_growth * 0.9))
    bull = max(base * (1 + max(forecast_bull.revenue_growth - forecast_base.revenue_growth, 0.02) * 2.5), base * 1.15)
    bear = min(base * (1 - max(forecast_base.revenue_growth - forecast_bear.revenue_growth, 0.02) * 2.2), company_profile.last_close * 0.95)
    scenarios = [
        ScenarioValue(name='bear', probability=0.25, implied_value_per_share=round(bear, 2)),
        ScenarioValue(name='base', probability=0.50, implied_value_per_share=round(base, 2)),
        ScenarioValue(name='bull', probability=0.25, implied_value_per_share=round(bull, 2)),
    ]
    weighted = sum(item.probability * item.implied_value_per_share for item in scenarios)
    upside = ((weighted / company_profile.last_close) - 1.0) * 100.0
    return ScenarioValuation(
        current_price=company_profile.last_close,
        weighted_value_per_share=round(weighted, 2),
        implied_upside_pct=round(upside, 2),
        scenarios=scenarios,
    )
