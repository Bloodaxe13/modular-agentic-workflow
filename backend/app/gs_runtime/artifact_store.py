from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class RunArtifactStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def create_run_dir(self, ticker: str) -> Path:
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        run_dir = self.root / f'{stamp}-{ticker.lower()}'
        (run_dir / 'artifacts').mkdir(parents=True, exist_ok=True)
        (run_dir / 'raw').mkdir(parents=True, exist_ok=True)
        return run_dir

    def write_json(self, path: str | Path, payload: Any) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')
        return target

    def write_text(self, path: str | Path, content: str) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding='utf-8')
        return target
