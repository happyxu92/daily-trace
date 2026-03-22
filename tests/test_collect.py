"""Tests for git collector module."""
import pytest
import sys
import os
import tempfile
import subprocess
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dailytrace.collect import GitCollector


class TestGitCollector:
    """Tests for GitCollector."""

    def test_collector_creation(self):
        """Test that collector can be created."""
        collector = GitCollector(poll_interval=60)
        assert collector.poll_interval == 60

    def test_is_git_repo(self):
        """Test git repo detection."""
        collector = GitCollector()
        with tempfile.TemporaryDirectory() as tmpdir:
            assert not collector._is_git_repo(tmpdir)
            
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)
            assert collector._is_git_repo(tmpdir)

    def test_get_current_branch(self):
        """Test getting current branch."""
        collector = GitCollector()
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)
            branch = collector._get_current_branch(tmpdir)
            assert branch in ["main", "master", "unknown"]

    def test_get_recent_commits_empty(self):
        """Test getting commits from non-git directory."""
        collector = GitCollector()
        commits = collector._get_recent_commits("/nonexistent/path")
        assert commits == []

    def test_get_recent_commits_no_git(self):
        """Test getting commits from non-git directory."""
        collector = GitCollector()
        with tempfile.TemporaryDirectory() as tmpdir:
            commits = collector._get_recent_commits(tmpdir)
            assert commits == []

    def test_collect_no_repos(self):
        """Test collect with no configured repos."""
        collector = GitCollector()
        with patch("dailytrace.collect.load_config", return_value={"repos": []}):
            events = collector.collect()
            assert events == []

    def test_collect_with_mock_repo(self):
        """Test collect with a mock git repository."""
        collector = GitCollector()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)
            subprocess.run(
                ["git", "config", "user.email", "test@test.com"],
                cwd=tmpdir, capture_output=True
            )
            subprocess.run(
                ["git", "config", "user.name", "Test"],
                cwd=tmpdir, capture_output=True
            )
            
            test_file = os.path.join(tmpdir, "test.txt")
            with open(test_file, "w") as f:
                f.write("test")
            subprocess.run(["git", "add", "."], cwd=tmpdir, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "Test commit"],
                cwd=tmpdir, capture_output=True
            )
            
            commits = collector._get_recent_commits(tmpdir)
            assert len(commits) >= 1
            assert commits[0]["commit_message"] == "Test commit"

    def test_collect_returns_events(self):
        """Test that collect returns events list."""
        collector = GitCollector()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["git", "init"], cwd=tmpdir, capture_output=True)
            
            with patch("dailytrace.collect.load_config", return_value={"repos": [tmpdir]}):
                with patch("dailytrace.collect.write_event"):
                    events = collector.collect()
                    assert isinstance(events, list)