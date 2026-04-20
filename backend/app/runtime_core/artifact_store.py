from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .schemas import ArtifactRecord, ArtifactSpec, WorkflowRun


class LocalArtifactStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def write_artifact(self, *, run: WorkflowRun, node_name: str, artifact_spec: ArtifactSpec, payload: Any) -> ArtifactRecord:
        rel = Path(run.run_id) / 'artifacts' / f'{artifact_spec.type}.json'
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
        return ArtifactRecord(artifact_id=f'{run.run_id}-{artifact_spec.type}', run_id=run.run_id, node_name=node_name, artifact_type=artifact_spec.type, path=str(rel), status='validated')

    def write_manifest(self, *, run: WorkflowRun, artifacts: Iterable[ArtifactRecord]) -> Path:
        manifest = self.root / run.run_id / 'manifest.json'
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({'run_id': run.run_id, 'artifacts': [artifact.model_dump() for artifact in artifacts]}, indent=2), encoding='utf-8')
        return manifest
