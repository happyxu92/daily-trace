"""Tests for aggregator module."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dailytrace.aggregator import Aggregator, WorkItem


def test_work_item_creation():
    """Test work item creation."""
    item = WorkItem("2026-03-22T10:00:00Z")
    assert item.id
    assert item.start_ts == "2026-03-22T10:00:00Z"
    assert item.end_ts == "2026-03-22T10:00:00Z"
    assert item.weight == 0


def test_work_item_add_git_event():
    """Test adding a git event to work item."""
    item = WorkItem("2026-03-22T10:00:00Z")
    event = {
        "id": "test-1",
        "source": "git",
        "payload": {
            "repo_path": "/test/repo",
            "commit_message": "Test commit"
        }
    }
    item.add_event(event)
    assert "git" in item.sources
    assert "git:/test/repo" in item.tags
    assert item.weight == 3


def test_aggregator_empty_events():
    """Test aggregator with no events."""
    agg = Aggregator()
    items = agg.aggregate_events([])
    assert len(items) == 0


def test_aggregator_single_event():
    """Test aggregator with single event."""
    agg = Aggregator()
    events = [
        {
            "id": "test-1",
            "ts": "2026-03-22T10:00:00Z",
            "source": "git",
            "payload": {"repo_path": "/test/repo", "commit_message": "Test"}
        }
    ]
    items = agg.aggregate_events(events)
    assert len(items) == 1
    assert items[0].sources == ["git"]


def test_aggregator_multiple_related_events():
    """Test aggregating related events within time window."""
    agg = Aggregator(window_minutes=30)
    events = [
        {
            "id": "test-1",
            "ts": "2026-03-22T10:00:00Z",
            "source": "git",
            "payload": {"repo_path": "/test/repo", "commit_message": "Test 1"}
        },
        {
            "id": "test-2",
            "ts": "2026-03-22T10:20:00Z",
            "source": "git",
            "payload": {"repo_path": "/test/repo", "commit_message": "Test 2"}
        }
    ]
    items = agg.aggregate_events(events)
    assert len(items) == 1
    assert len(items[0].event_ids) == 2


def test_aggregator_unrelated_events():
    """Test that unrelated events create separate work items."""
    agg = Aggregator(window_minutes=30)
    events = [
        {
            "id": "test-1",
            "ts": "2026-03-22T10:00:00Z",
            "source": "git",
            "payload": {"repo_path": "/test/repo1", "commit_message": "Test"}
        },
        {
            "id": "test-2",
            "ts": "2026-03-22T12:00:00Z",
            "source": "git",
            "payload": {"repo_path": "/test/repo2", "commit_message": "Test"}
        }
    ]
    items = agg.aggregate_events(events)
    assert len(items) == 2


def test_aggregator_mixed_sources():
    """Test aggregating events from different sources."""
    agg = Aggregator(window_minutes=30)
    events = [
        {
            "id": "test-1",
            "ts": "2026-03-22T10:00:00Z",
            "source": "window",
            "payload": {"app_name": "VS Code", "window_title": "test.py"}
        },
        {
            "id": "test-2",
            "ts": "2026-03-22T10:10:00Z",
            "source": "fs",
            "payload": {"path": "/test/test.py"}
        }
    ]
    items = agg.aggregate_events(events)
    assert len(items) >= 1