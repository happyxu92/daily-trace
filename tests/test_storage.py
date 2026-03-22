"""Tests for storage module."""
import os
import json
import tempfile
import pytest
from datetime import date
from pathlib import Path

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import dailytrace.storage as storage


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def setup_storage(temp_dir):
    """Setup storage with temporary directory."""
    base = Path(temp_dir) / ".dailytrace"
    log_dir = base / "logs"
    config_file = base / "config.json"
    state_file = base / "state.json"
    
    base.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    storage.DEFAULT_BASE_DIR = base
    storage.DEFAULT_LOG_DIR = log_dir
    storage.DEFAULT_CONFIG_FILE = config_file
    storage.DEFAULT_STATE_FILE = state_file
    
    yield temp_dir
    
    storage.DEFAULT_BASE_DIR = Path.home() / ".dailytrace"
    storage.DEFAULT_LOG_DIR = storage.DEFAULT_BASE_DIR / "logs"
    storage.DEFAULT_CONFIG_FILE = storage.DEFAULT_BASE_DIR / "config.json"
    storage.DEFAULT_STATE_FILE = storage.DEFAULT_BASE_DIR / "state.json"


def test_default_config(setup_storage):
    """Test default configuration."""
    config = storage.get_default_config()
    assert "log_dir" in config
    assert "watch_dirs" in config
    assert "repos" in config
    assert "plugins" in config


def test_save_and_load_config(setup_storage, temp_dir):
    """Test saving and loading configuration."""
    test_config = {"test_key": "test_value", "repos": ["/test/repo"]}
    storage.save_config(test_config)
    loaded = storage.load_config()
    assert loaded["test_key"] == "test_value"
    assert loaded["repos"] == ["/test/repo"]


def test_load_config_returns_defaults_if_missing(setup_storage):
    """Test that loading config returns defaults if no file exists."""
    config = storage.load_config()
    assert "log_dir" in config
    assert "plugins" in config


def test_save_and_load_state(setup_storage):
    """Test saving and loading state."""
    test_state = {"running": True, "started_at": "2026-01-01T00:00:00Z"}
    storage.save_state(test_state)
    loaded = storage.load_state()
    assert loaded["running"] is True
    assert loaded["started_at"] == "2026-01-01T00:00:00Z"


def test_write_and_read_events(setup_storage):
    """Test writing and reading events."""
    event = {
        "id": "test-123",
        "ts": "2026-03-22T10:00:00Z",
        "source": "git",
        "payload": {"message": "test"}
    }
    storage.write_event(event)
    events = storage.get_today_events()
    assert len(events) == 1
    assert events[0]["id"] == "test-123"


def test_read_events_for_specific_day(setup_storage):
    """Test reading events for a specific day."""
    event = {"id": "test-456", "ts": "2026-03-22T10:00:00Z", "source": "fs", "payload": {}}
    storage.write_event(event)
    events = storage.read_events(date.today())
    assert len(events) == 1


def test_clear_day(setup_storage):
    """Test clearing events for a day."""
    event = {"id": "test-789", "ts": "2026-03-22T10:00:00Z", "source": "git", "payload": {}}
    storage.write_event(event)
    storage.clear_day(date.today())
    events = storage.get_today_events()
    assert len(events) == 0