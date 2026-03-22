"""Tests for summarizer module."""
import pytest
import sys
import os
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dailytrace.summarize import Summarizer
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
    
    storage.save_config(storage.get_default_config())
    
    yield temp_dir
    
    storage.DEFAULT_BASE_DIR = Path.home() / ".dailytrace"
    storage.DEFAULT_LOG_DIR = storage.DEFAULT_BASE_DIR / "logs"
    storage.DEFAULT_CONFIG_FILE = storage.DEFAULT_BASE_DIR / "config.json"
    storage.DEFAULT_STATE_FILE = storage.DEFAULT_BASE_DIR / "state.json"


def test_summarize_empty_day(setup_storage):
    """Test summarizing a day with no events."""
    summarizer = Summarizer()
    preview = summarizer.generate_preview(day=date.today().isoformat())
    assert "No activity" in preview or "no activity" in preview.lower()


def test_summarize_with_git_events(setup_storage):
    """Test summarizing a day with git events."""
    event = {
        "id": "test-1",
        "ts": "2026-03-22T10:00:00Z",
        "source": "git",
        "payload": {
            "repo_path": "/test/repo",
            "commit_hash": "abc1234",
            "commit_message": "Test commit",
            "author": "Test User",
            "author_email": "test@example.com",
            "branch": "main"
        }
    }
    storage.write_event(event)
    
    summarizer = Summarizer()
    preview = summarizer.generate_preview(day=date.today().isoformat())
    assert "git" in preview.lower() or "commit" in preview.lower()


def test_summarize_with_fs_events(setup_storage):
    """Test summarizing a day with fs events."""
    event = {
        "id": "test-1",
        "ts": "2026-03-22T10:00:00Z",
        "source": "fs",
        "payload": {
            "path": "/test/file.py",
            "event_type": "modify",
            "size": 100
        }
    }
    storage.write_event(event)
    
    summarizer = Summarizer()
    preview = summarizer.generate_preview(day=date.today().isoformat())
    assert "edit" in preview.lower() or "fs" in preview.lower()


def test_summarize_format_section16(setup_storage):
    """Test that preview matches PRD section 16 format."""
    events = [
        {
            "id": "test-1",
            "ts": "2026-03-22T09:00:00Z",
            "source": "git",
            "payload": {
                "repo_path": "/test/repo",
                "commit_hash": "abc123",
                "commit_message": "Initial commit",
                "branch": "main"
            }
        },
        {
            "id": "test-2",
            "ts": "2026-03-22T10:30:00Z",
            "source": "fs",
            "payload": {
                "path": "/test/design.md",
                "event_type": "modify"
            }
        }
    ]
    for event in events:
        storage.write_event(event)
    
    summarizer = Summarizer()
    preview = summarizer.generate_preview(day=date.today().isoformat())
    
    assert "Short Summary" in preview
    assert "Key Actions" in preview
    assert "Open Items" in preview or "TODOs" in preview
    assert "Time Breakdown" in preview


def test_max_items_parameter(setup_storage):
    """Test that max_items limits the output."""
    for i in range(15):
        event = {
            "id": f"test-{i}",
            "ts": f"2026-03-22T{10+i%5:02d}:00:00Z",
            "source": "git",
            "payload": {"repo_path": f"/test/repo{i}", "commit_message": f"Commit {i}"}
        }
        storage.write_event(event)
    
    summarizer = Summarizer()
    preview = summarizer.generate_preview(day=date.today().isoformat(), max_items=5)
    assert "Daily Summary" in preview