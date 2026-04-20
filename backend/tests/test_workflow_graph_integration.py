from pathlib import Path

from backend.app.gs_runtime.orchestrator import GSResearchOrchestrator
from backend.app.gs_runtime.runner import GSResearchRunner
from backend.app.gs_runtime.schemas import ResearchRunRequest
from backend.app.gs_runtime.seeded_executor import SeededAgentExecutor
from backend.app.gs_runtime.workflow import build_workflow_graph, resolve_execution_order



def test_workflow_graph_builds_expected_agent_nodes():
    graph = build_workflow_graph()
    assert len(graph.nodes) == 15
    assert 'filings_agent' in graph.nodes
    assert 'assembly_agent' in graph.nodes
    assert 'citation_verifier' in graph.nodes



def test_workflow_resolves_topological_execution_order():
    graph = build_workflow_graph()
    order = resolve_execution_order(graph)
    assert order[0] == 'filings_agent'
    assert order.index('assembly_agent') > order.index('thesis_agent')
    assert order.index('citation_verifier') > order.index('assembly_agent')
    assert order.index('red_team_agent') > order.index('assembly_agent')



def test_orchestrator_preview_uses_graph_backed_order():
    orchestrator = GSResearchOrchestrator()
    preview = orchestrator.preview_run(ResearchRunRequest(ticker='CUV', company_name='CLINUVEL PHARMACEUTICALS LIMITED', exchange='ASX'))
    names = [item.agent_name for item in preview.agent_requests]
    assert names == resolve_execution_order(build_workflow_graph())



def test_runner_writes_runtime_core_manifest(tmp_path: Path):
    seed_path = Path(__file__).resolve().parents[1] / 'seeds' / 'cuv_seed.json'
    runner = GSResearchRunner(artifact_root=tmp_path, agent_executor=SeededAgentExecutor(seed_path))
    result = runner.run(ResearchRunRequest(ticker='CUV', company_name='CLINUVEL PHARMACEUTICALS LIMITED', exchange='ASX'))
    manifest_path = result.run_dir / 'runtime_core' / result.run_dir.name / 'manifest.json'
    assert manifest_path.exists()
    manifest_text = manifest_path.read_text(encoding='utf-8')
    assert 'assembled_report_packet' in manifest_text
    assert 'citation_verification_packet' in manifest_text
