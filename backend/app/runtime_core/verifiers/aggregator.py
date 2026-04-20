from __future__ import annotations

from ..schemas import VerificationDecision, VerificationReport


class VerificationAggregator:
    def aggregate(self, reports: list[VerificationReport]) -> dict:
        revision_targets: list[str] = []
        blocking_verifiers: list[str] = []

        if any(report.decision == VerificationDecision.FAIL_TERMINAL for report in reports):
            return {
                "decision": VerificationDecision.FAIL_TERMINAL,
                "revision_targets": [],
                "blocking_verifiers": [report.verifier_name for report in reports if report.decision == VerificationDecision.FAIL_TERMINAL],
            }

        if any(report.decision == VerificationDecision.ESCALATE for report in reports):
            return {
                "decision": VerificationDecision.ESCALATE,
                "revision_targets": [],
                "blocking_verifiers": [report.verifier_name for report in reports if report.decision == VerificationDecision.ESCALATE],
            }

        for report in reports:
            if report.decision == VerificationDecision.REVISE:
                blocking_verifiers.append(report.verifier_name)
                for target in report.revision_targets:
                    if target not in revision_targets:
                        revision_targets.append(target)

        if revision_targets:
            return {
                "decision": VerificationDecision.REVISE,
                "revision_targets": revision_targets,
                "blocking_verifiers": blocking_verifiers,
            }

        return {
            "decision": VerificationDecision.PASS,
            "revision_targets": [],
            "blocking_verifiers": [],
        }
