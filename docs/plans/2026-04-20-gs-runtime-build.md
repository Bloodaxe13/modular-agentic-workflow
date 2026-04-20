# GS Runtime Build Implementation Plan

> For Hermes: execute this with strict TDD and verification-driven automation.

Last updated: 2026-04-20 16:09 AEST

Goal: turn the current scaffold into a runnable GS-quality research runtime with a locked 11-section report contract, deterministic calculators, durable run artifacts, verification stages, and a real CUV execution path.

Architecture:
- Keep the runtime artifact-backed and bounded around the OpenAI Responses API.
- Use structured per-agent outputs plus deterministic calculators before thesis/valuation narration.
- Persist every run as a durable packet with raw agent outputs, derived artifacts, final JSON, and markdown.

Planned work:
1. Add failing tests for the 11-section contract, deterministic calculators, artifact persistence, and end-to-end offline orchestration.
2. Implement runtime schemas/contracts for acquisition packets, synthesis packets, verification packets, and final report.
3. Implement deterministic calculators for derived metrics, peer filtering, scenario valuation, and consistency checks.
4. Implement durable artifact storage and run manifests.
5. Implement Responses API execution with structured JSON-schema outputs and optional web-tool policies.
6. Implement the orchestration pipeline and final markdown assembly.
7. Add API/CLI run surfaces.
8. Run targeted tests, full suite, py_compile, and a real CUV run with durable artifacts.
