# Modular Agentic Workflow

Last updated: 2026-04-20 16:18 AEST

Blank-slate modular workflow project for reusable agent runtimes.

This repository is intentionally being repositioned away from any one prior workflow.
It is meant to become a reusable substrate that other agents can adopt in unrelated projects.

Current design center:
- graph-driven workflow execution
- typed artifacts and manifests
- policy-controlled scheduling
- generic executors (`Responses`, deterministic, hybrid)
- verifier-driven revision routing
- domain workflows mounted on top later

Current implemented surface:
- prompt registry and Responses request builder
- runtime-core graph/state/artifact/scheduler modules
- generic executor layer
- graph node runner
- verifier aggregation + revision-routing primitives
- tests and smoke validation

Positioning rule:
- runtime core first
- mounted domain workflows second
- if a design choice only makes sense for one old workflow, it probably does not belong in runtime core
