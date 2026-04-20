from pathlib import Path

from backend.app.runtime_core import (
    AgentNodeSpec,
    ArtifactRecord,
    ArtifactSpec,
    ToolPolicy,
    TriggerRequest,
    WorkflowGraph,
    WorkflowRun,
    WorkflowRunState,
)
from backend.app.runtime_core.executors.deterministic import DeterministicExecutor
from backend.app.runtime_core.runner import GraphNodeRunner
from backend.app.runtime_core.artifact_store import LocalArtifactStore
from backend.app.runtime_core.verifiers.aggregator import VerificationAggregator
from backend.app.runtime_core.schemas import VerificationReport, VerificationDecision, NodeExecutionStatus


def _node(name: str, *, requires=None, emits=None, downstream=None):
    return AgentNodeSpec(
        name=name,
        stage="test",
        role="tester",
        description=f"node {name}",
        prompt_template=f"Prompt for {name}",
        tool_policy=ToolPolicy(),
        input_artifacts=requires or [],
        output_artifacts=emits or [],
        downstream_candidates=downstream or [],
    )


def test_graph_node_runner_executes_ready_node_and_persists_artifact(tmp_path: Path):
    filings = _node("filings_agent", emits=["filings_packet"], downstream=["business_model_agent"])
    graph = WorkflowGraph(nodes=[filings])
    run = WorkflowRun(run_id="run-exec-1", workflow_name="demo")
    state = WorkflowRunState.initialize(graph=graph, run=run)
    store = LocalArtifactStore(root=tmp_path)

    executor = DeterministicExecutor(engine=lambda context: {"ticker": context["ticker"], "kind": "filings"})
    runner = GraphNodeRunner(executors={"filings_agent": executor}, artifact_store=store)

    result = runner.run_ready_node(state=state, node_name="filings_agent", context={"ticker": "CUV"})

    assert result["node_name"] == "filings_agent"
    assert result["artifacts_written"][0].artifact_type == "filings_packet"
    assert state.execution_index["filings_agent"].status == NodeExecutionStatus.COMPLETED
    assert (tmp_path / result["artifacts_written"][0].path).exists()


def test_verification_aggregator_requests_revision_targets():
    aggregator = VerificationAggregator()
    reports = [
        VerificationReport(verifier_name="citation_verifier", decision=VerificationDecision.REVISE, issues=["missing source"], revision_targets=["assembly_agent"]),
        VerificationReport(verifier_name="consistency_checker", decision=VerificationDecision.PASS, issues=[]),
    ]

    outcome = aggregator.aggregate(reports)

    assert outcome["decision"] == VerificationDecision.REVISE
    assert outcome["revision_targets"] == ["assembly_agent"]
    assert outcome["blocking_verifiers"] == ["citation_verifier"]


def test_revision_routing_marks_failed_node_and_requeues_revision_target():
    thesis = _node("thesis_agent", emits=["thesis_packet"], downstream=["assembly_agent"])
    assembly = _node("assembly_agent", requires=["thesis_packet"], emits=["assembled_report"])
    graph = WorkflowGraph(nodes=[thesis, assembly])
    run = WorkflowRun(run_id="run-exec-2", workflow_name="demo")
    state = WorkflowRunState.initialize(graph=graph, run=run)

    state.record_artifact(
        ArtifactRecord(
            artifact_id="a1",
            run_id=run.run_id,
            node_name="thesis_agent",
            artifact_type="thesis_packet",
            path="artifacts/thesis_packet.json",
            status="validated",
        )
    )
    state.refresh_ready_queue()
    state.execution_index["assembly_agent"].status = NodeExecutionStatus.COMPLETED

    aggregator = VerificationAggregator()
    outcome = aggregator.aggregate([
        VerificationReport(
            verifier_name="red_team_agent",
            decision=VerificationDecision.REVISE,
            issues=["counter-case unanswered"],
            revision_targets=["assembly_agent"],
        )
    ])

    state.apply_revision_outcome(source_node="assembly_agent", outcome=outcome)

    assert state.execution_index["assembly_agent"].status == NodeExecutionStatus.READY
    assert any(item.node_name == "assembly_agent" for item in state.ready_queue())
