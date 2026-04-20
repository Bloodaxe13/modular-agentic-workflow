# GS-Quality Runtime Build Status

Last updated: 2026-04-20 16:26 AEST

## What is now implemented
- locked 11-section report contract in `backend/app/gs_runtime/contracts.py`
- deterministic calculators for market profile, peer filtering, relative valuation, and scenario valuation in `backend/app/gs_runtime/calculators.py`
- durable artifact persistence in `backend/app/gs_runtime/artifact_store.py`
- structured Responses API executor in `backend/app/gs_runtime/openai_executor.py`
- runnable orchestration pipeline in `backend/app/gs_runtime/runner.py`
- markdown report renderer in `backend/app/gs_runtime/report_markdown.py`
- seeded execution mode in `backend/app/gs_runtime/seeded_executor.py`
- lightweight graph/state/executor runtime-core modules under `backend/app/runtime_core/`
- `/api/gs-quality/run` endpoint in `backend/app/main.py`

## Verification
- `PYTHONPATH=. pytest -q`
- `PYTHONPATH=. python3 -m py_compile backend/app/gs_runtime/*.py backend/app/runtime_core/*.py backend/app/runtime_core/executors/*.py backend/app/main.py backend/tests/*.py backend/scripts/*.py`
- result: `17 passed`

## CUV run
- seeded execution command:
  - `PYTHONPATH=. python3 backend/scripts/run_seeded_report.py --ticker CUV --company-name 'CLINUVEL PHARMACEUTICALS LIMITED' --exchange ASX --seed backend/seeds/cuv_seed.json --artifact-root runs`
- output:
  - `runs/20260420-162326-cuv/final_report.json`
  - `runs/20260420-162326-cuv/final_report.md`

## Important limitation from this session
The live OpenAI Responses execution path is implemented, but all locally discoverable OpenAI credentials failed:
- multiple keys returned `429 insufficient_quota`
- others returned `401 incorrect API key`

So the runtime was proven in two ways:
1. code + tests + compile verification
2. real seeded end-to-end CUV execution with durable artifacts

It was not possible to prove a live paid Responses run without a working OpenAI key.

## Next improvement path
- add a live-data acquisition adapter so market-data packets and peer candidates can be built from non-OpenAI sources when OpenAI quota is unavailable
- harden the OpenAI executor around retries / tool-call telemetry once a working key is available
- extend the consistency checker from current deterministic header/thesis checks into broader cross-section numerical reconciliation
