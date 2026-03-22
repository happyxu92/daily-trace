"""Storage module for config, state, and logs."""
import json
import os
import gzip
from datetime import date
from pathlib import Path
from typing import Any, Optional
import uuid


DEFAULT_BASE_DIR = Path.home() / ".dailytrace"
DEFAULT_LOG_DIR = DEFAULT_BASE_DIR / "logs"
DEFAULT_CONFIG_FILE = DEFAULT_BASE_DIR / "config.json"
DEFAULT_STATE_FILE = DEFAULT_BASE_DIR / "state.json"

DEFAULT_WATCH_DIRS = [str(Path.home() / "projects"), str(Path.home() / "Documents")]
DEFAULT_WATCH_EXTENSIONS = [".md", ".py", ".js", ".go", ".rs", ".txt", ".json", ".yaml", ".yml"]
DEFAULT_REPOS = []
DEFAULT_WINDOW_SAMPLE_INTERVAL = 15
DEFAULT_AGGREGATE_WINDOW_MINUTES = 30
DEFAULT_GIT_POLL_INTERVAL = 60
DEFAULT_EXCLUDE_APPS = ["1Password", "Keychain Access", "1Password 7"]
DEFAULT_EXCLUDE_PATHS = ["/Users"]

DEFAULT_CONFIG = {
    "log_dir": str(DEFAULT_LOG_DIR),
    "watch_dirs": DEFAULT_WATCH_DIRS,
    "watch_extensions": DEFAULT_WATCH_EXTENSIONS,
    "repos": DEFAULT_REPOS,
    "window_sample_interval_s": DEFAULT_WINDOW_SAMPLE_INTERVAL,
    "aggregate_window_minutes": DEFAULT_AGGREGATE_WINDOW_MINUTES,
    "git_poll_interval_s": DEFAULT_GIT_POLL_INTERVAL,
    "exclude_apps": DEFAULT_EXCLUDE_APPS,
    "exclude_paths": DEFAULT_EXCLUDE_PATHS,
    "plugins": {
        "git": True,
        "window": True,
        "fs": True
    }
}


def ensure_base_dir() -> Path:
    """Ensure the base directory and subdirectories exist."""
    DEFAULT_BASE_DIR.mkdir(parents=True, exist_ok=True)
    DEFAULT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_BASE_DIR


def get_default_config() -> dict:
    """Return the default configuration."""
    return DEFAULT_CONFIG.copy()


def load_config() -> dict:
    """Load configuration from file, or return defaults."""
    ensure_base_dir()
    if DEFAULT_CONFIG_FILE.exists():
        with open(DEFAULT_CONFIG_FILE, "r") as f:
            config = json.load(f)
            for key, value in DEFAULT_CONFIG.items():
                if key not in config:
                    config[key] = value
            return config
    return get_default_config()


def save_config(config: dict) -> None:
    """Save configuration to file."""
    ensure_base_dir()
    with open(DEFAULT_CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def load_state() -> dict:
    """Load state from file."""
    ensure_base_dir()
    if DEFAULT_STATE_FILE.exists():
        with open(DEFAULT_STATE_FILE, "r") as f:
            return json.load(f)
    return {
        "running": False,
        "started_at": None,
        "last_git_commit": {},
        "last_fs_check": {},
        "work_items": []
    }


def save_state(state: dict) -> None:
    """Save state to file."""
    ensure_base_dir()
    with open(DEFAULT_STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def get_log_path(day: Optional[date] = None) -> Path:
    """Get the log file path for a given day."""
    if day is None:
        day = date.today()
    ensure_base_dir()
    return DEFAULT_LOG_DIR / f"{day.isoformat()}.jsonl"


def write_event(event: dict) -> None:
    """Append an event to today's log file."""
    log_path = get_log_path()
    with open(log_path, "a") as f:
        f.write(json.dumps(event) + "\n")


def read_events(day: Optional[date] = None) -> list[dict]:
    """Read all events for a given day."""
    log_path = get_log_path(day)
    events = []
    if log_path.exists():
        with open(log_path, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        events.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return events


def get_today_events() -> list[dict]:
    """Read all events for today."""
    return read_events(date.today())


def clear_day(day: date) -> None:
    """Clear all events for a given day."""
    log_path = get_log_path(day)
    if log_path.exists():
        log_path.unlink()