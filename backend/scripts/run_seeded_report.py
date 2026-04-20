from __future__ import annotations

import argparse
from pathlib import Path

from backend.app.gs_runtime import GSResearchRunner, SeededAgentExecutor
from backend.app.gs_runtime.schemas import ResearchRunRequest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--ticker', required=True)
    parser.add_argument('--company-name', required=True)
    parser.add_argument('--exchange', default=None)
    parser.add_argument('--seed', required=True)
    parser.add_argument('--artifact-root', default='runs')
    args = parser.parse_args()

    runner = GSResearchRunner(
        artifact_root=Path(args.artifact_root),
        agent_executor=SeededAgentExecutor(args.seed),
    )
    result = runner.run(
        ResearchRunRequest(
            ticker=args.ticker,
            company_name=args.company_name,
            exchange=args.exchange,
        )
    )
    print(result.run_dir)
    print(result.run_dir / 'final_report.json')
    print(result.run_dir / 'final_report.md')


if __name__ == '__main__':
    main()
