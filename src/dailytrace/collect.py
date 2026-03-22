"""Collect module for gathering events from various sources."""
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid
import platform

from .storage import load_config, load_state, save_state, write_event


def create_event(source: str, payload: dict) -> dict:
    """Create a standardized event."""
    return {
        "id": str(uuid.uuid4()),
        "ts": datetime.utcnow().isoformat() + "Z",
        "source": source,
        "payload": payload
    }


class GitCollector:
    """Git commit collector using polling."""

    def __init__(self, poll_interval: int = 60):
        self.poll_interval = poll_interval
        self._last_commit_cache = {}

    def collect(self) -> list[dict]:
        """Collect git commits from configured repositories."""
        config = load_config()
        repos = config.get("repos", [])
        events = []
        
        for repo_path in repos:
            repo_path = os.path.expanduser(repo_path)
            if not os.path.isdir(repo_path):
                continue
            
            commits = self._get_recent_commits(repo_path)
            for commit in commits:
                events.append(create_event("git", commit))
                write_event(events[-1])
        
        return events

    def _get_recent_commits(self, repo_path: str) -> list[dict]:
        """Get recent commits from a repository."""
        if not self._is_git_repo(repo_path):
            return []
        
        cache_key = repo_path
        last_commit = self._last_commit_cache.get(cache_key)
        
        try:
            result = subprocess.run(
                ["git", "log", "-10", "--format=%H|%an|%ae|%s|%ci", "--date=iso"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode != 0:
                return []
            
            commits = []
            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue
                parts = line.split("|")
                if len(parts) >= 5:
                    commit_hash = parts[0][:7]
                    commit = {
                        "repo_path": repo_path,
                        "branch": self._get_current_branch(repo_path),
                        "commit_hash": commit_hash,
                        "author": parts[1],
                        "author_email": parts[2],
                        "commit_message": parts[3],
                        "ts": parts[4].strip(),
                    }
                    
                    if last_commit is None or commit["commit_hash"] != last_commit:
                        commits.append(commit)
                        self._last_commit_cache[cache_key] = commit["commit_hash"]
            
            return commits
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return []

    def _is_git_repo(self, path: str) -> bool:
        """Check if a directory is a git repository."""
        git_dir = os.path.join(path, ".git")
        return os.path.isdir(git_dir)

    def _get_current_branch(self, repo_path: str) -> str:
        """Get the current branch name."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except subprocess.TimeoutExpired:
            pass
        return "unknown"


class FSCollector:
    """File system collector using polling."""

    def __init__(self, poll_interval: int = 5):
        self.poll_interval = poll_interval
        self._last_modified = {}

    def collect(self) -> list[dict]:
        """Collect file system changes from watched directories."""
        config = load_config()
        watch_dirs = config.get("watch_dirs", [])
        extensions = config.get("watch_extensions", [])
        exclude_paths = config.get("exclude_paths", [])
        
        events = []
        
        for watch_dir in watch_dirs:
            watch_dir = os.path.expanduser(watch_dir)
            if not os.path.isdir(watch_dir):
                continue
            
            files = self._scan_directory(watch_dir, extensions, exclude_paths)
            for file_path, mtime in files.items():
                cache_key = file_path
                last_mtime = self._last_modified.get(cache_key)
                
                if last_mtime is None or mtime > last_mtime:
                    self._last_modified[cache_key] = mtime
                    
                    try:
                        stat = os.stat(file_path)
                        event = create_event("fs", {
                            "path": file_path,
                            "event_type": "modify" if last_mtime else "create",
                            "ts": datetime.fromtimestamp(mtime).isoformat(),
                            "size": stat.st_size
                        })
                        events.append(event)
                        write_event(event)
                    except OSError:
                        pass
        
        return events

    def _scan_directory(self, directory: str, extensions: list, exclude_paths: list) -> dict:
        """Scan directory for files with matching extensions."""
        files = {}
        
        try:
            for root, dirs, filenames in os.walk(directory):
                root_path = Path(root)
                
                skip = False
                for excl in exclude_paths:
                    if str(root_path).startswith(os.path.expanduser(excl)):
                        skip = True
                        break
                if skip:
                    continue
                
                for filename in filenames:
                    if any(filename.endswith(ext) for ext in extensions):
                        try:
                            file_path = os.path.join(root, filename)
                            mtime = os.path.getmtime(file_path)
                            files[file_path] = mtime
                        except OSError:
                            pass
        except OSError:
            pass
        
        return files


class WindowCollector:
    """Window title collector with macOS fallback."""

    def __init__(self, sample_interval: int = 15):
        self.sample_interval = sample_interval
        self._last_window = None
        self._last_ts = None

    def collect(self) -> list[dict]:
        """Collect active window title."""
        config = load_config()
        exclude_apps = config.get("exclude_apps", [])
        
        window_info = self._get_active_window()
        
        if window_info:
            app_name = window_info.get("app_name", "")
            
            if app_name in exclude_apps:
                return []
            
            event = create_event("window", window_info)
            write_event(event)
            return [event]
        
        return []

    def _get_active_window(self) -> Optional[dict]:
        """Get the active window information."""
        system = platform.system()
        
        if system == "Darwin":
            return self._get_macos_window()
        else:
            return self._get_fallback_window()

    def _get_macos_window(self) -> Optional[dict]:
        """Get active window on macOS using AppleScript."""
        try:
            script = '''
            tell application "System Events"
                set frontApp to first application process whose frontmost is true
                set appName to name of frontApp
            end tell
            tell application appName
                if it is running then
                    try
                        set windowTitle to name of front window
                    on error
                        set windowTitle to ""
                    end try
                else
                    set windowTitle to ""
                end if
            end tell
            return appName & "|||" & windowTitle
            '''
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=3
            )
            
            if result.returncode == 0:
                parts = result.stdout.strip().split("|||")
                app_name = parts[0] if len(parts) > 0 else "Unknown"
                window_title = parts[1] if len(parts) > 1 else ""
                
                return {
                    "app_name": app_name,
                    "window_title": window_title,
                    "ts": datetime.utcnow().isoformat() + "Z",
                    "is_active": True
                }
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
            pass
        
        return None

    def _get_fallback_window(self) -> Optional[dict]:
        """Fallback for non-macOS systems."""
        return None