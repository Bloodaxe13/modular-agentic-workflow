# Modular Agent Runtime Implementation Plan

> For Hermes: implement this as runtime-core first, domain workflow second.

Last updated: 2026-04-20 15:48 AEST

## Goal
Turn the current scaffold into a reusable OpenAI Responses API runtime where agents, tools, artifacts, triggers, and verifier feedback loops are modular and graph-driven.

## Architecture
Build a domain-independent `runtime_core` that understands nodes, tools, artifacts, queue state, and verifier outcomes. Then mount equity research as one domain graph on top. The first proof should be a tiny graph, not the full research stack.

## Phase 1 — Runtime core
### Task 1
Create `backend/app/runtime_core/schemas.py`
Define:
- `WorkflowRun`
- `NodeSpec`
- `ToolSpec`
- `ArtifactSpec`
- `TriggerRequest`
- `ExecutionQueueItem`
- `NodeExecutionRecord`

### Task 2
Create `backend/app/runtime_core/agent_registry.py`
Load node specs independent of the current linear orchestrator.

### Task 3
Create `backend/app/runtime_core/tool_registry.py`
Represent native Responses tools and non-Responses tools under one interface.

### Task 4
Create `backend/app/runtime_core/graph.py`
Support node dependencies, required artifacts, emitted artifacts, verifier gates, and downstream candidates.

### Task 5
Create `backend/app/runtime_core/run_state.py`
Implement queue state and node execution status transitions.

### Task 6
Create `backend/app/runtime_core/artifact_store.py`
Persist typed artifacts and manifests to disk.

## Phase 2 — Execution adapters
### Task 7
Create `backend/app/runtime_core/executors/responses_agent.py`
Wrap one bounded Responses API node execution.

### Task 8
Create `backend/app/runtime_core/executors/deterministic.py`
Support deterministic engines as first-class nodes.

### Task 9
Create `backend/app/runtime_core/executors/hybrid.py`
Support deterministic-output-plus-LLM-interpretation nodes.

## Phase 3 — Scheduler and triggers
### Task 10
Create `backend/app/runtime_core/scheduler.py`
Scheduler should:
- inspect ready nodes
- validate trigger requests
- enqueue downstream nodes
- respect policy constraints

### Task 11
Create structured trigger contract support
Agents emit trigger requests; scheduler validates against graph.

## Phase 4 — Verification loop
### Task 12
Create `backend/app/runtime_core/verifiers/aggregator.py`
Aggregate verifier outcomes in code.

### Task 13
Add revision routing semantics
Support `needs_revision`, `rejected_by_verifier`, and targeted requeueing.

## Phase 5 — Equity-research domain mount
### Task 14
Create `backend/app/domain_equity_research/artifacts.py`
Define research-specific artifact schemas.

### Task 15
Create `backend/app/domain_equity_research/node_specs.py`
Move current agent prompt specs into graph-aware node specs.

### Task 16
Create `backend/app/domain_equity_research/workflow.py`
Define the equity research DAG:
- acquisition in parallel
- synthesis joins
- assembly
- verification
- revision loop

## Phase 6 — Tiny vertical slice before full workflow
### Task 17
Implement first slice only:
- filings_agent
- market_data_agent
- business_model_agent
- assembly_agent
- consistency_checker

### Task 18
Add tests proving:
- downstream nodes wait for artifacts
- verifier can reject and route back
- manifests/artifacts persist correctly

## Phase 7 — Full graph expansion
### Task 19
Add:
- news_sentiment_agent
- industry_agent
- industry_analysis_agent
- historical_financials_engine + agent
- forecast_agent
- valuation_engine + agent
- catalysts_risks_agent
- thesis_agent
- citation_verifier
- red_team_agent

## Phase 8 — Generality proof
### Task 20
Create a second non-equity workflow using the same runtime core.
If this is painful, the runtime is still too domain-specific.

## Verification standard
For each phase:
- targeted tests
- full test suite
- `python3 -m py_compile ...`
- artifact-producing smoke run

## Success condition
The runtime is successful when:
- workflow topology is graph config, not orchestrator code
- agents can request downstream work without recursive prompt-level calling
- artifacts are durable and typed
- verifiers can block and route revisions
- the same runtime core can support a second domain workflow
