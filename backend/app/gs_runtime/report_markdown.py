from __future__ import annotations

from .contracts import GSReport, ReportSectionId

TITLES = {
    ReportSectionId.HEADER: 'Header block',
    ReportSectionId.INVESTMENT_THESIS: 'Investment thesis',
    ReportSectionId.BUSINESS_DESCRIPTION: 'Business description',
    ReportSectionId.INDUSTRY_COMPETITION: 'Industry and competitive position',
    ReportSectionId.FINANCIAL_ANALYSIS: 'Financial analysis',
    ReportSectionId.FORECASTS: 'Forecasts',
    ReportSectionId.VALUATION: 'Valuation',
    ReportSectionId.CATALYSTS: 'Catalysts',
    ReportSectionId.RISKS: 'Risks',
    ReportSectionId.ESG_GOVERNANCE: 'ESG and governance',
    ReportSectionId.APPENDIX: 'Appendix',
}


def render_report_markdown(report: GSReport) -> str:
    lines = [
        f'# {report.header.ticker} — GS-Quality Research Report',
        '',
        f'- Company: {report.header.company_name}',
        f'- Exchange: {report.header.exchange or "unknown"}',
        f'- Rating: {report.header.rating}',
        f'- Price target: {report.header.price_target:.2f}',
        f'- Implied return: {report.header.implied_return_pct:.1f}%',
        f'- Last close: {report.header.last_close:.3f}',
        f'- Generated at: {report.header.generated_at}',
        '',
    ]
    for section in report.sections:
        lines.append(f'## {TITLES[section.section_id]}')
        lines.append(section.content_markdown.strip())
        if section.citations:
            lines.append('')
            lines.append('Sources:')
            for citation in section.citations:
                lines.append(f'- {citation}')
        lines.append('')
    lines.append('## Verification summary')
    lines.append(f'- Citation check: {"PASS" if report.verification_summary.citation_passed else "FAIL"}')
    lines.append(f'- Consistency check: {"PASS" if report.verification_summary.consistency_passed else "FAIL"}')
    lines.append(f'- Red-team summary: {report.verification_summary.red_team_summary}')
    if report.verification_summary.open_questions:
        lines.append('- Open questions:')
        for item in report.verification_summary.open_questions:
            lines.append(f'  - {item}')
    return '\n'.join(lines).strip() + '\n'
