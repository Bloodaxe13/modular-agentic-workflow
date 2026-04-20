from pathlib import Path

from backend.app.gs_runtime.schemas import ResearchRunRequest
from backend.app.gs_runtime.contracts import GSReport, ReportSectionId
from backend.app.gs_runtime.calculators import calculate_market_profile, filter_peer_candidates, build_relative_valuation
from backend.app.gs_runtime.artifact_store import RunArtifactStore
from backend.app.gs_runtime.runner import GSResearchRunner


class FakeExecutor:
    def run_agent(self, agent_name, *, run_request, context, response_schema, prompt_spec):
        payloads = {
            "filings_agent": {
                "summary": "Primary-source evidence shows CLINUVEL is a profitable specialty pharmaceutical company built around SCENESSE with vitiligo optionality.",
                "items": [
                    {
                        "title": "CLINUVEL H1 FY26 results",
                        "url": "https://www.clinuvel.com/2026/02/half-year-results-presentation-20260226/",
                        "publisher": "CLINUVEL",
                        "published_at": "2026-02-26",
                        "source_type": "company_filing",
                        "snippet": "Revenue rose 4% to A$36.9m while cash reserves increased to A$233.0m.",
                    }
                ],
            },
            "market_data_agent": {
                "currency": "AUD",
                "last_close": 9.165,
                "shares_outstanding": 50123630,
                "cash": 232999375,
                "debt": 0,
                "revenue_ttm": 105300000,
                "ebitda_ttm": 41000000,
                "net_income_ttm": 36200000,
                "eps_fy1": 0.73,
                "eps_fy2": 0.79,
                "fcf": 29000000,
                "dividend_yield": 0.012,
                "consensus_price_target": None,
                "consensus_eps_fy1": None,
                "consensus_eps_fy2": None,
                "peer_candidates": [
                    {
                        "ticker": "SWTX",
                        "name": "SpringWorks Therapeutics",
                        "region": "US",
                        "market_cap": 3900000000,
                        "business_model": "specialty pharma rare disease",
                        "ev_to_revenue": 8.5,
                        "pe_fy1": None,
                    },
                    {
                        "ticker": "IPD",
                        "name": "ImpediMed",
                        "region": "AU",
                        "market_cap": 120000000,
                        "business_model": "medical devices",
                        "ev_to_revenue": 6.0,
                        "pe_fy1": None,
                    },
                    {
                        "ticker": "NSR",
                        "name": "Nanosonics",
                        "region": "AU",
                        "market_cap": 1300000000,
                        "business_model": "healthcare equipment",
                        "ev_to_revenue": 7.2,
                        "pe_fy1": 48.0,
                    },
                    {
                        "ticker": "MTRX",
                        "name": "Montero Biopharma",
                        "region": "EU",
                        "market_cap": 700000000,
                        "business_model": "specialty pharma orphan disease",
                        "ev_to_revenue": 4.2,
                        "pe_fy1": 18.0,
                    },
                ],
                "sources": [
                    {
                        "title": "ASX CUV snapshot",
                        "url": "https://www.asx.com.au/markets/company/cuv",
                        "publisher": "ASX",
                        "published_at": None,
                        "source_type": "market_data",
                        "snippet": "Last close A$9.165 and market cap A$461.4m.",
                    }
                ],
            },
            "news_sentiment_agent": {
                "summary": "Recent coverage is focused on vitiligo trial progress and dermatology conference positioning.",
                "items": [
                    {
                        "title": "Phase III vitiligo recruitment reached 200 patients",
                        "url": "https://www.globenewswire.com/news-release/2025/05/07/3075714/0/en/CLINUVEL-recruits-200-patients-in-Phase-III-vitiligo-trial-CUV105.html",
                        "publisher": "GlobeNewswire",
                        "published_at": "2025-05-07",
                        "source_type": "news",
                        "snippet": "First results expected in 2H 2026.",
                    }
                ],
            },
            "industry_agent": {
                "summary": "CUV sits in orphan/specialty pharma with a niche commercial base and optionality into broader pigment-disease treatment.",
                "market_structure": "Niche orphan-disease franchise with a larger but more competitive vitiligo opportunity.",
                "peer_candidates": [
                    {
                        "ticker": "CLNX",
                        "name": "CellNexis",
                        "region": "US",
                        "market_cap": 900000000,
                        "business_model": "specialty pharma rare disease",
                        "ev_to_revenue": 5.5,
                        "pe_fy1": 20.0,
                    }
                ],
                "sources": [
                    {
                        "title": "EMA Scenesse EPAR",
                        "url": "https://www.ema.europa.eu/en/medicines/human/EPAR/scenesse",
                        "publisher": "EMA",
                        "published_at": None,
                        "source_type": "regulator",
                        "snippet": "Scenesse is authorized in the EU for prevention of phototoxicity in adult EPP patients.",
                    }
                ],
            },
            "business_model_agent": {
                "section_markdown": "CLINUVEL is currently a profitable orphan-drug franchise centered on SCENESSE, with the investment question focused on whether it can extend into broader photomedicine and vitiligo care.",
                "key_points": ["Commercial base is real", "Revenue concentration remains high"],
                "citations": ["https://www.clinuvel.com/2026/02/half-year-results-presentation-20260226/"],
            },
            "industry_analysis_agent": {
                "section_markdown": "The current moat is based on orphan-disease approvals and specialist-centre familiarity, while the key competitive battleground is vitiligo where CUV will need differentiation against existing therapies.",
                "key_points": ["EPP niche is defensible", "Vitiligo is the optionality field"],
                "citations": ["https://www.ema.europa.eu/en/medicines/human/EPAR/scenesse"],
            },
            "historical_financials_agent": {
                "section_markdown": "Historical financials show real scaling with strong cash accumulation, but H1 FY26 also showed that earnings can lag revenue growth when expansion spending rises.",
                "key_points": ["Profitable small-cap biotech is unusual", "Cash is a major part of the equity story"],
                "citations": ["https://www.clinuvel.com/investor/financial-summary/"],
            },
            "forecast_agent": {
                "base_case": {"revenue_growth": 0.08, "ebit_margin": 0.34, "fcf_conversion": 0.75},
                "bull_case": {"revenue_growth": 0.14, "ebit_margin": 0.38, "fcf_conversion": 0.82},
                "bear_case": {"revenue_growth": 0.02, "ebit_margin": 0.25, "fcf_conversion": 0.60},
                "narrative": "The 6-12 month setup is driven by continued SCENESSE compounding plus rising confidence in the vitiligo program before the 2H 2026 readout.",
                "citations": ["https://www.globenewswire.com/news-release/2025/05/07/3075714/0/en/CLINUVEL-recruits-200-patients-in-Phase-III-vitiligo-trial-CUV105.html"],
            },
            "valuation_agent": {
                "section_markdown": "Valuation points to upside when combining a cash-backed operating franchise with probability-weighted optionality for vitiligo, with relative valuation acting as a cross-check on scenario values.",
                "key_points": ["Cash is 50%+ of market cap", "The market is not paying much for platform optionality"],
                "citations": ["https://www.asx.com.au/markets/company/cuv"],
            },
            "catalysts_risks_agent": {
                "catalysts_markdown": "Key catalysts are vitiligo data timing, evidence that expansion spend is productive, and continued SCENESSE commercial progression.",
                "risks_markdown": "Main risks are franchise concentration, pipeline monetisation failure, and cost growth outpacing earnings.",
                "catalysts": [
                    {"name": "CUV105 data timing", "timing": "2H 2026", "probability": 0.6, "per_share_impact": 2.0}
                ],
                "risks": [
                    {"name": "SCENESSE concentration", "probability": 0.35, "per_share_impact": -1.8}
                ],
                "citations": ["https://www.globenewswire.com/news-release/2025/05/07/3075714/0/en/CLINUVEL-recruits-200-patients-in-Phase-III-vitiligo-trial-CUV105.html"],
            },
            "thesis_agent": {
                "rating": "Buy",
                "variant_view": "The market still prices CUV primarily as a niche orphan-drug annuity rather than as a cash-backed platform with a dated vitiligo catalyst path.",
                "why_now": "The next 6-12 months should force a clearer view on whether the vitiligo program deserves real value assignment.",
                "section_markdown": "Buy CUV with a 12-month target above the current price because investors are underweighting both the cash support and the probability that vitiligo progress changes the valuation frame.",
                "citations": ["https://www.clinuvel.com/2026/02/half-year-results-presentation-20260226/"],
            },
            "assembly_agent": {
                "summary": "Assembled successfully.",
            },
            "citation_verifier": {
                "passed": True,
                "unsupported_claims": [],
                "notes": "All sections retained supporting citations.",
            },
            "red_team_agent": {
                "counter_case": "Vitiligo optionality may never monetize and the stock may remain a cash-rich single-product orphan franchise.",
                "open_questions": ["How differentiated is CUV105 vs current vitiligo treatments?"],
            },
        }
        return response_schema.model_validate(payloads[agent_name])


def test_market_profile_and_peer_filtering():
    profile = calculate_market_profile(
        last_close=9.165,
        shares_outstanding=50_123_630,
        cash=232_999_375,
        debt=0,
        revenue_ttm=105_300_000,
        ebitda_ttm=41_000_000,
        net_income_ttm=36_200_000,
        fcf=29_000_000,
        dividend_yield=0.012,
    )
    assert round(profile.market_cap, 3) == round(9.165 * 50_123_630, 3)
    assert round(profile.enterprise_value, 1) == round(profile.market_cap - 232_999_375, 1)
    assert profile.ev_to_revenue is not None

    peers = filter_peer_candidates(
        company_market_cap=profile.market_cap,
        company_business_model="specialty pharma orphan disease",
        candidates=[
            {"ticker": "A", "region": "AU", "market_cap": 700_000_000, "business_model": "specialty pharma orphan disease", "ev_to_revenue": 4.0, "pe_fy1": 18.0},
            {"ticker": "B", "region": "AU", "market_cap": 90_000_000, "business_model": "medical devices", "ev_to_revenue": 7.0, "pe_fy1": None},
        ],
    )
    assert [peer.ticker for peer in peers] == ["A"]

    relative = build_relative_valuation(company_profile=profile, peers=peers)
    assert relative.selected_peer_count == 1
    assert relative.implied_value_per_share is not None


def test_artifact_store_persists_manifest_and_markdown(tmp_path: Path):
    store = RunArtifactStore(tmp_path)
    run_dir = store.create_run_dir("CUV")
    store.write_json(run_dir / "manifest.json", {"ticker": "CUV"})
    store.write_text(run_dir / "report.md", "# CUV")

    assert (run_dir / "manifest.json").exists()
    assert (run_dir / "report.md").read_text(encoding="utf-8") == "# CUV"


def test_runner_builds_full_report_contract(tmp_path: Path):
    runner = GSResearchRunner(artifact_root=tmp_path, agent_executor=FakeExecutor())
    result = runner.run(ResearchRunRequest(ticker="CUV", company_name="CLINUVEL PHARMACEUTICALS LIMITED", exchange="ASX"))

    report = GSReport.model_validate_json((result.run_dir / "final_report.json").read_text(encoding="utf-8"))
    assert report.header.ticker == "CUV"
    assert len(report.sections) == len(ReportSectionId)
    assert report.sections[0].section_id == ReportSectionId.HEADER
    assert "Buy" in report.sections[1].content_markdown
    assert result.verification.consistency_passed is True
    assert (result.run_dir / "final_report.md").exists()
    assert (result.run_dir / "artifacts" / "market_data.json").exists()
