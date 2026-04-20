from pathlib import Path

from backend.app.runtime_core.agent_registry import AgentRegistry
from backend.app.runtime_core.artifact_store import LocalArtifactStore
from backend.app.runtime_core.graph import WorkflowGraph
from backend.app.runtime_core.run_state import WorkflowRunState
from backend.app.runtime_core.schemas import (
    AgentNodeSpec,
    ArtifactRecord,
    ArtifactSpec,
    ExecutionQueueItem,
    NodeExecutionStatus,
    ToolPolicy,
    TriggerRequest,
    WorkflowRun,
)
from backend.app.runtime_core.scheduler import RuntimeScheduler


def _node(name: str, *, requires: list[str] | None = None, emits: list[str] | None = None, downstream: list[str] | None = None) -> AgentNodeSpec:
    return AgentNodeSpec(
        name=name,
        stage="test",
        role="tester",
        description=f"node {name}",
        prompt_template=f"Run {name}",
        tool_policy=ToolPolicy(),
        input_artifacts=requires or [],
        output_artifacts=emits or [],
        downstream_candidates=downstream or [],
    )


def test_graph_blocks_nodes_until_required_artifacts_exist():
    filings = _node("filings_agent", emits=["filings_packet"], downstream=["business_model_agent"])
    business = _node("business_model_agent", requires=["filings_packet"], emits=["business_model_section"])
    graph = WorkflowGraph(nodes=[filings, business])
    state = WorkflowRunState.initialize(graph=graph, run=WorkflowRun(run_id="run-1", workflow_name="demo"))

    ready_before = {item.node_name for item in state.ready_queue()}
    assert ready_before == {"filings_agent"}

    state.record_artifact(
        ArtifactRecord(
            artifact_id="art-1",
            run_id="run-1",
            node_name="filings_agent",
            artifact_type="filings_packet",
            path="artifacts/filings_packet.json",
            status="validated",
        )
    )
    state.refresh_ready_queue()

    ready_after = {item.node_name for item in state.ready_queue()}
    assert ready_after == {"filings_agent", "business_model_agent"}



def test_artifact_store_persists_artifact_and_manifest(tmp_path: Path):
    store = LocalArtifactStore(root=tmp_path)
    run = WorkflowRun(run_id="run-2", workflow_name="demo")
    spec = ArtifactSpec(type="filings_packet")

    record = store.write_artifact(run=run, node_name="filings_agent", artifact_spec=spec, payload={"ticker": "CUV"})

    assert record.path.endswith("filings_packet.json")
    payload_path = tmp_path / record.path
    assert payload_path.exists()
    assert '"ticker": "CUV"' in payload_path.read_text(encoding="utf-8")

    manifest_path = store.write_manifest(run=run, artifacts=[record])
    assert manifest_path.exists()
    assert "filings_packet" in manifest_path.read_text(encoding="utf-8")



def test_scheduler_validates_trigger_requests_against_graph():
    filings = _node("filings_agent", emits=["filings_packet"], downstream=["business_model_agent"])
    business = _node("business_model_agent", requires=["filings_packet"], emits=["business_model_section"])
    graph = WorkflowGraph(nodes=[filings, business])
    registry = AgentRegistry.from_nodes([filings, business])
    state = WorkflowRunState.initialize(graph=graph, run=WorkflowRun(run_id="run-3", workflow_name="demo"))
    scheduler = RuntimeScheduler(graph=graph, registry=registry)

    artifact = ArtifactRecord(
        artifact_id="art-2",
        run_id="run-3",
        node_name="filings_agent",
        artifact_type="filings_packet",
        path="artifacts/filings_packet.json",
        status="validated",
    )
    state.record_artifact(artifact)

    trigger = TriggerRequest(
        source_node="filings_agent",
        target_node="business_model_agent",
        reason="filings_ready",
        required_artifacts=["filings_packet"],
    )
    scheduled = scheduler.apply_trigger_requests(state=state, trigger_requests=[trigger])

    assert [item.node_name for item in scheduled] == ["business_model_agent"]
    assert state.execution_index["business_model_agent"].status == NodeExecutionStatus.READY



def test_scheduler_rejects_invalid_downstream_trigger_request():
    filings = _node("filings_agent", emits=["filings_packet"], downstream=[])
    business = _node("business_model_agent", requires=["filings_packet"], emits=["business_model_section"])
    graph = WorkflowGraph(nodes=[filings, business])
    registry = AgentRegistry.from_nodes([filings, business])
    state = WorkflowRunState.initialize(graph=graph, run=WorkflowRun(run_id="run-4", workflow_name="demo"))
    scheduler = RuntimeScheduler(graph=graph, registry=registry)

    state.record_artifact(
        ArtifactRecord(
            artifact_id="art-3",
            run_id="run-4",
            node_name="filings_agent",
            artifact_type="filings_packet",
            path="artifacts/filings_packet.json",
            status="validated",
        )
    )

    invalid_trigger = TriggerRequest(
        source_node="filings_agent",
        target_node="business_model_agent",
        reason="illegal_direct_trigger",
        required_artifacts=["filings_packet"],
    )

    try:
        scheduler.apply_trigger_requests(state=state, trigger_requests=[invalid_trigger])
    except ValueError as exc:
        assert "not an allowed downstream candidate" in str(exc)
    else:
        raise AssertionError("Expected invalid trigger request to raise ValueError")
