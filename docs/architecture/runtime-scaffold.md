# GS-Quality Runtime Scaffold

Last updated: 2026-04-20 15:30 AEST

This project is being repositioned as a blank-slate modular agentic workflow scaffold.
It should not be optimized around AzimuthAI-Research-V2 or any one domain pipeline.

Principles:
- Responses API runtime
- GPT-5.4 family by default
- `web_search` for internet queries
- `web_browse` in research-agent stacks
- explicit repo-defined prompts
- no Hermes persona pollution
- general across any company

Current scaffold:
- prompt registry
- runtime schemas
- Responses API request builder
- lightweight orchestrator
- FastAPI preview endpoint
- tests
- initial `runtime_core/` package with schemas, graph, run-state, artifact store, scheduler, generic executors, graph node runner, and verifier aggregation / revision-routing primitives

Not built yet:
- graph runtime with typed artifacts and trigger scheduling wired into the live orchestrator
- runtime-core human-gate executor
- full 11-section JSON contract
- deterministic financial / DCF / comps engines
- live verification execution wiring across domain workflows
- final report assembly pipeline

Next-step architecture:
- see `docs/architecture/modular-agent-runtime.md`
