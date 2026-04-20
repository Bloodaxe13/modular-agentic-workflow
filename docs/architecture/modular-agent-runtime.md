# Modular Agent Runtime

Last updated: 2026-04-20 16:05 AEST

## Purpose
Design a blank-slate OpenAI Responses API runtime for modular agentic workflows that can be reused across unrelated projects.

This runtime should not be optimized around Azimuth, equity research, or any previously defined workflow.
Those workflows are examples of what it should be able to host later, not the design center.

The key requirement is not just “many prompts.”
It is a runtime where:
- agents are independently defined
- tools are independently defined
- artifacts are first-class
- downstream agents are triggered through explicit contracts
- verification and feedback loops are built into the runtime
- domain workflows are graph configuration, not hardcoded orchestration

## Core stance
Do not let agents call each other directly in an ad hoc way.
That creates brittle recursive chains, weak observability, and hard-to-debug state.

Instead:
1. an agent receives context + tools + input artifacts
2. it produces structured outputs and optional trigger intents
3. the orchestrator validates those outputs
4. the orchestrator decides which downstream nodes to enqueue next

So “agents trigger each other” should mean:
- agents emit structured trigger requests
- the runtime resolves those requests against a graph + policy layer
- the runtime schedules the next agent(s)

Not:
- free-form agent-to-agent recursive calling inside prompts

## Why the current scaffold is not enough
Current scaffold is a good start, but it is still mostly:
- prompt registry
- request builder
- fixed linear preview order

It still reads too much like the front-end of a specific future research workflow rather than a blank-slate workflow engine.

It does not yet provide:
- a graph runtime
- typed artifact contracts
- run-state persistence
- trigger intents and downstream scheduling
- verification gates before promotion
- retry / escalation policy
- budget / model routing policy
- reusable domain-independent node semantics

## Main challenges we need to solve

### 1. Linear pipelines are too rigid
Some workflows are sequential, but real agentic work is usually a DAG with joins, retries, and branch-specific verification.

Example:
- filings, market data, news, and industry should run in parallel
- synthesis agents should wait on specific upstream artifacts
- valuation should not run until deterministic financial outputs exist
- red team should be able to send the thesis back to earlier nodes

### 2. LLMs should not own state transitions alone
If the model decides what happened without a deterministic contract, the runtime becomes ambiguous.

Need:
- explicit node status
- explicit artifact creation
- explicit trigger events
- explicit failure / retry semantics

### 3. Tool use must be modular and policy-driven
Different agents need different tool stacks, budgets, and model classes.

Need:
- tool registry
- tool policy per agent/node
- model routing by task class
- bounded tool permissions and domain filters

### 4. Verification cannot be bolted on at the end
Citation checks, consistency checks, and adversarial checks should be first-class graph stages with authority over progression.

### 5. Domain logic must stay outside the runtime core
The runtime should not know anything specific about equities, filings, or valuation.
Those belong in:
- domain-specific node definitions
- artifact schemas
- workflow graph configs

## Runtime architecture

### Layer 1 — Agent specification layer
Each agent is a declarative spec, not hardcoded branching logic.

Agent spec should define:
- `name`
- `stage`
- `role`
- `description`
- `model_policy`
- `tool_policy`
- `input_artifacts`
- `output_artifacts`
- `trigger_emissions`
- `success_contract`
- `failure_contract`
- `prompt_template`

Important:
- prompts are only one part of the spec
- the runtime must understand the inputs/outputs around the prompt

### Layer 2 — Tool registry layer
Tools should be registered independently from agents.

Each tool spec should define:
- `tool_name`
- `provider`
- `runtime_type` (`responses_native`, `python_callable`, `http`, `deterministic_engine`)
- `input_schema`
- `output_schema`
- `cost_class`
- `side_effect_level`
- `allowed_agent_classes`

This lets the runtime do:
- policy validation before execution
- logging and telemetry by tool
- replay / mocking in tests
- swapping implementations without changing the agent graph

### Layer 3 — Artifact layer
Artifacts are the core coordination protocol.

Agents should read artifacts and write artifacts.
They should not depend on hidden in-memory context between nodes.

Artifact classes should include:
- `raw_input_packet`
- `evidence_packet`
- `market_data_packet`
- `news_packet`
- `industry_packet`
- `business_model_section`
- `historical_financials_section`
- `forecast_packet`
- `valuation_packet`
- `catalysts_risks_packet`
- `thesis_packet`
- `assembled_report`
- `citation_verification_report`
- `consistency_report`
- `red_team_report`
- `judge_report`
- `run_manifest`

Each artifact needs:
- typed schema
- provenance
- `run_id`
- `node_id`
- `created_at`
- parent artifact references
- status (`draft`, `validated`, `rejected`, `superseded`)

## Layer 4 — Run state machine
A workflow run needs explicit state, not just a loop.

Core runtime objects:
- `WorkflowRun`
- `NodeExecution`
- `ArtifactRecord`
- `TriggerEvent`
- `ExecutionQueueItem`

Node execution statuses:
- `pending`
- `ready`
- `running`
- `blocked`
- `waiting_for_dependencies`
- `failed_retryable`
- `failed_terminal`
- `completed`
- `rejected_by_verifier`

This gives us:
- resumability
- retries
- graph inspection
- human/operator debugging

## Layer 5 — Trigger graph
The graph should be configurable and domain-level, not buried inside Python if/else chains.

Each node definition should declare:
- upstream dependencies
- required artifact types
- optional artifact types
- emitted artifact types
- possible trigger events
- downstream candidates
- verifier gates

Example trigger types:
- `artifact_created`
- `artifact_validated`
- `verification_failed`
- `needs_revision`
- `manual_review_required`
- `budget_exceeded`
- `missing_dependency`

A downstream node should only become `ready` when:
- required dependencies exist
- required verifier gates passed
- policy allows execution

## Layer 6 — Execution adapters
Not every node should be a pure Responses API call.

We need node executors for different classes:
- `ResponsesAgentExecutor`
- `DeterministicFunctionExecutor`
- `HybridNodeExecutor`
- `HumanApprovalExecutor`

Examples:
- `filings_agent` -> Responses agent with web tools
- `historical_financials_engine` -> deterministic Python engine
- `valuation_engine` -> deterministic Python engine
- `valuation_agent` -> Responses agent that interprets deterministic outputs
- `consistency_checker` -> mostly deterministic checker, optional LLM judge supplement

This is critical.
If everything is treated as “just another agent,” the runtime becomes expensive and unreliable.

## Layer 7 — Verification and feedback loop
Verification nodes need authority to change graph state.

Pattern:
1. synthesis or assembly node emits artifact
2. verifier nodes evaluate it
3. runtime aggregates verifier outcomes
4. runtime either:
   - promotes artifact to validated
   - routes back to source node(s) with structured revision task
   - escalates to human review

The feedback loop should be deterministic where possible.

Example revision flow:
- `citation_verifier` returns unsupported claims -> send revision request to `assembly_agent`
- `consistency_checker` detects mismatch between thesis and valuation -> send revision request to `thesis_agent` and/or `valuation_agent`
- `red_team_agent` finds unanswered counter-case -> enqueue `catalysts_risks_agent` or `thesis_agent`

## Layer 8 — Judge aggregation layer
Do not let one more LLM “judge the judges.”
Aggregate verifier outcomes in code.

Need a deterministic aggregator that decides:
- pass
- revise
- escalate
- fail terminal

Example aggregation rules:
- any fatal consistency mismatch -> reject assembly output
- unsupported factual-claim rate above threshold -> revise
- strong red-team objection unanswered -> revise or escalate
- all required checks passed -> promote artifact

## Layer 9 — Policy layer
A reusable runtime needs execution policy separate from the graph.

Policy should cover:
- model routing
- token budgets
- retry limits
- max fan-out
- allowed tools by node class
- web access rules
- side-effect approvals
- timeout / fallback behavior

Example:
- cheap web-enabled acquisition agents -> `gpt-5.4-mini`
- synthesis / thesis agents -> `gpt-5.4`
- deterministic engines preferred before valuation/thesis interpretation

## Layer 10 — Observability layer
Every run should emit durable telemetry and artifacts.

Need:
- run manifest
- node execution log
- tool-call log
- artifact index
- cost/tokens per node
- verifier outcomes
- retry history

This is essential because modular agent systems fail silently unless the runtime makes state visible.

## Recommended file/module layout

```text
backend/app/runtime_core/
  agent_registry.py
  tool_registry.py
  artifact_store.py
  graph.py
  scheduler.py
  policies.py
  run_state.py
  executors/
    responses_agent.py
    deterministic.py
    hybrid.py
    human_gate.py
  verifiers/
    aggregator.py
  telemetry.py

backend/app/domain_equity_research/
  workflow.py
  artifacts.py
  node_specs.py
  prompts/
  deterministic_engines/
    historical_financials.py
    valuation.py

backend/app/api/
  preview.py
  run.py
  resume.py
  inspect.py
```

## How the equity research workflow should map onto this runtime

### Parallel acquisition phase
Run in parallel:
- filings_agent
- market_data_agent
- news_sentiment_agent
- industry_agent

Outputs:
- evidence packets / source packets
- market data packet
- news packet
- industry packet

### Synthesis phase
Triggered once required acquisition artifacts exist:
- business_model_agent
- industry_analysis_agent
- historical_financials_engine + historical_financials_agent
- forecast_agent
- valuation_engine + valuation_agent
- catalysts_risks_agent

### Thesis and assembly phase
Triggered after synthesis packets exist:
- thesis_agent
- assembly_agent

### Verification phase
Triggered after assembled report exists:
- citation_verifier
- consistency_checker
- red_team_agent
- optional judge aggregator node in code

### Feedback phase
Verification emits structured revision requests.
Runtime routes those back to the responsible node(s).

### Finalization phase
If verification passes:
- mark final artifacts validated
- emit final report packet
- emit run manifest
- emit operator summary

## Design rules for the Responses API specifically

### 1. Keep each node bounded
A node should do one coherent unit of work.
Do not create one giant super-agent that tries to do the whole workflow through tool calls.

### 2. Prefer artifact handoff over long conversational continuation
Cross-node communication should be artifact-based, not one giant threaded model conversation.

### 3. Native tools are node-local capabilities, not workflow topology
A node may have `web_search` or `web_browse`, but the workflow graph still decides downstream execution.

### 4. Deterministic engines should produce the numbers
LLMs should interpret deterministic outputs, not invent them.

### 5. Trigger intents must be structured
A node can emit something like:
```json
{
  "trigger_requests": [
    {
      "target": "valuation_agent",
      "reason": "forecast_packet_validated",
      "required_artifacts": ["forecast_packet", "market_data_packet"]
    }
  ]
}
```
But the orchestrator must validate that against the graph.

## Initial build order

### Slice 1 — Runtime core, minimal
Build:
- agent registry
- tool registry
- artifact store
- workflow graph spec
- queue/scheduler
- run manifest

### Slice 2 — One small working graph
Implement a tiny flow:
- filings_agent
- market_data_agent
- business_model_agent
- assembly_agent
- consistency_checker

### Slice 3 — Revision loop
Add verifier-driven rejection / revision routing.

### Slice 4 — Deterministic hybrid nodes
Add historical financials engine and valuation engine.

### Slice 5 — Full equity research graph
Expand to the full node set.

### Slice 6 — Domain independence proof
Add a second workflow using the same runtime core to prove the architecture is truly general.

## Important anti-patterns
Avoid:
- one giant orchestrator with hardcoded per-agent branching
- agent-to-agent recursion inside prompts
- hidden in-memory handoffs instead of artifacts
- LLM judge-of-judges aggregation
- using only markdown summaries instead of typed artifacts
- bolting verification on after final assembly
- letting domain-specific logic leak into runtime_core

## Bottom line
The right architecture is:
- graph-driven
- artifact-backed
- policy-controlled
- hybrid deterministic + LLM
- verifier-authoritative
- reusable across domains

Equity research is one example workflow that can sit on top of this runtime.
But the reusable product is the workflow engine itself.
It should feel like a blank-slate modular agentic workflow system that other agents can adopt in unrelated projects without inheriting Azimuth-specific assumptions.
