from __future__ import annotations

from fastapi import FastAPI

from backend.app.gs_runtime import GSResearchOrchestrator
from backend.app.gs_runtime.schemas import ResearchRunRequest

app = FastAPI(title='Azimuth GS Research Runtime', version='0.2.0')
orchestrator = GSResearchOrchestrator()


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/api/gs-quality/preview')
def preview(request: ResearchRunRequest):
    return orchestrator.preview_run(request).model_dump()


@app.post('/api/gs-quality/run')
def run(request: ResearchRunRequest):
    return orchestrator.run(request).model_dump()
