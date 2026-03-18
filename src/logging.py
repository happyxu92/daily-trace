import os
import json
from datetime import datetime
from pathlib import Path


def write_event(event: dict, base_dir: str):
    base = Path(base_dir).expanduser()
    day = datetime.utcnow().date().isoformat()
    logs_dir = base
    logs_dir.mkdir(parents=True, exist_ok=True)
    path = logs_dir / f"{day}.jsonl"
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=False) + '\n')
    return str(path)
