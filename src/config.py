import os
import json
from pathlib import Path

DEFAULT_CONFIG = {
    "log_dir": "~/dailytrace/logs",
    "watch_dirs": ["~/projects","~/Documents"],
    "watch_extensions": [".md",".py",".js",".go",".rs",".txt"],
    "repos": [],
    "window_sample_interval_s": 15,
    "aggregate_window_minutes": 30,
    "exclude_apps": ["1Password","Keychain Access"],
    "exclude_paths": [],
    "llm": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "api_key_env": "DAILYTRACE_OPENAI_KEY",
        "upload_raw": False
    }
}

CONFIG_PATH = Path.home() / '.dailytrace_config.json'


def load_config():
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            # merge defaults
            merged = DEFAULT_CONFIG.copy()
            merged.update(cfg)
            return merged
        except Exception:
            pass
    return DEFAULT_CONFIG


def save_config(cfg: dict):
    os.makedirs(CONFIG_PATH.parent, exist_ok=True)
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
    return CONFIG_PATH
