"""Summarizer module for generating markdown previews."""
from datetime import datetime
from typing import Optional

from .aggregator import Aggregator
from .storage import load_config, read_events
from datetime import date


class Summarizer:
    """Generates markdown summaries from work items."""

    def __init__(self):
        config = load_config()
        window_minutes = config.get("aggregate_window_minutes", 30)
        self.aggregator = Aggregator(window_minutes=window_minutes)

    def generate_preview(self, day: Optional[str] = None, max_items: int = 10) -> str:
        """Generate a markdown preview summary."""
        if day:
            target_date = date.fromisoformat(day)
        else:
            target_date = date.today()

        events = read_events(target_date)
        
        if not events:
            return self._empty_summary(target_date)

        work_items = self.aggregator.aggregate_events(events)
        work_items = sorted(work_items, key=lambda w: w.weight, reverse=True)[:max_items]

        return self._format_summary(target_date, work_items, events)

    def _empty_summary(self, target_date: date) -> str:
        """Generate an empty summary message."""
        return f"""# Daily Summary - {target_date.isoformat()}

No activity recorded for this day.
"""

    def _format_summary(self, target_date: date, work_items: list, events: list) -> str:
        """Format the summary in the PRD section 16 style."""
        lines = []
        lines.append(f"# Daily Summary - {target_date.isoformat()}\n")

        lines.append("## Short Summary\n")
        
        git_events = [e for e in events if e.get("source") == "git"]
        fs_events = [e for e in events if e.get("source") == "fs"]
        window_events = [e for e in events if e.get("source") == "window"]
        
        summary_parts = []
        if git_events:
            repos = set()
            for e in git_events:
                repo = e.get("payload", {}).get("repo_path", "")
                if repo:
                    repos.add(repo.split("/")[-1])
            if repos:
                summary_parts.append(f"commit in {', '.join(repos)}")
        
        if fs_events:
            paths = set()
            for e in fs_events:
                path = e.get("payload", {}).get("path", "")
                if path:
                    paths.add(path.split("/")[-1])
            if paths:
                summary_parts.append(f"edited {len(paths)} files")
        
        if window_events:
            apps = set()
            for e in window_events:
                app = e.get("payload", {}).get("app_name", "")
                if app:
                    apps.add(app)
            if apps:
                summary_parts.append(f"active in {len(apps)} apps")
        
        lines.append(f"- Today: {', '.join(summary_parts) if summary_parts else 'no activity'}\n")
        lines.append("")

        lines.append("## Key Actions\n")
        
        seen_commits = set()
        for item in work_items:
            for event_id in item.event_ids:
                for event in events:
                    if event.get("id") == event_id and event.get("source") == "git":
                        payload = event.get("payload", {})
                        repo = payload.get("repo_path", "")
                        commit_hash = payload.get("commit_hash", "")
                        msg = payload.get("commit_message", "")
                        
                        if commit_hash not in seen_commits:
                            seen_commits.add(commit_hash)
                            repo_name = repo.split("/")[-1] if repo else "unknown"
                            lines.append(f"- {repo_name} — commit {commit_hash}: \"{msg}\"\n")

        fs_paths = {}
        for item in work_items:
            for event_id in item.event_ids:
                for event in events:
                    if event.get("id") == event_id and event.get("source") == "fs":
                        payload = event.get("payload", {})
                        path = payload.get("path", "")
                        if path:
                            fname = path.split("/")[-1]
                            if fname not in fs_paths:
                                fs_paths[fname] = path
        
        for fname, path in list(fs_paths.items())[:5]:
            lines.append(f"- Edited {fname}\n")
        
        lines.append("")

        lines.append("## Open Items / TODOs\n")
        lines.append("- (No tracked TODOs)\n")
        lines.append("")

        lines.append("## Time Breakdown\n")
        
        if work_items:
            times = []
            for item in work_items[:5]:
                start = item.start_ts[:5]
                end = item.end_ts[:5]
                times.append(f"- {start}–{end} — {item.summary}")
            lines.append("\n".join(times))
        else:
            lines.append("- No activity recorded\n")

        return "".join(lines)