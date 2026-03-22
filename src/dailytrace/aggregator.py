"""Aggregator module for converting events to work items."""
from datetime import datetime, timedelta
from typing import Optional
import uuid

from .storage import load_config, get_today_events


class WorkItem:
    """Represents a aggregated work item."""

    def __init__(self, start_ts: str):
        self.id = str(uuid.uuid4())
        self.start_ts = start_ts
        self.end_ts = start_ts
        self.sources = []
        self.tags = []
        self.event_ids = []
        self.summary = ""
        self.weight = 0

    def add_event(self, event: dict):
        """Add an event to this work item."""
        self.event_ids.append(event.get("id", ""))
        self.sources.append(event.get("source", "unknown"))
        
        source = event.get("source")
        payload = event.get("payload", {})
        
        if source == "git":
            repo = payload.get("repo_path", "")
            msg = payload.get("commit_message", "")
            self.tags.append(f"git:{repo}")
            self.weight += 3
            self.summary = f"Commits in {repo}"
        elif source == "fs":
            path = payload.get("path", "")
            self.tags.append(f"fs:{path}")
            self.weight += 1
            if not self.summary:
                self.summary = f"Files in {path}"
        elif source == "window":
            app = payload.get("app_name", "")
            title = payload.get("window_title", "")
            self.tags.append(f"window:{app}")
            self.weight += 1
            if not self.summary:
                self.summary = f"Working in {app}"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "start_ts": self.start_ts,
            "end_ts": self.end_ts,
            "sources": list(set(self.sources)),
            "tags": list(set(self.tags)),
            "events": self.event_ids,
            "short_summary": self.summary,
            "weight": self.weight
        }


class Aggregator:
    """Aggregates events into work items."""

    def __init__(self, window_minutes: int = 30):
        self.window_minutes = window_minutes

    def aggregate_events(self, events: list[dict]) -> list[WorkItem]:
        """Aggregate events into work items."""
        if not events:
            return []
        
        events = sorted(events, key=lambda e: e.get("ts", ""))
        
        work_items = []
        current_item = None
        
        for event in events:
            event_ts = event.get("ts", "")
            
            if not event_ts:
                continue
            
            try:
                event_time = datetime.fromisoformat(event_ts.replace("Z", "+00:00"))
            except ValueError:
                continue
            
            if current_item is None:
                current_item = WorkItem(event_ts)
                current_item.add_event(event)
            else:
                item_time = datetime.fromisoformat(current_item.start_ts.replace("Z", "+00:00"))
                time_diff = (event_time - item_time).total_seconds() / 60
                
                if time_diff <= self.window_minutes and self._is_related(event, current_item):
                    current_item.end_ts = event_ts
                    current_item.add_event(event)
                else:
                    work_items.append(current_item)
                    current_item = WorkItem(event_ts)
                    current_item.add_event(event)
        
        if current_item is not None:
            work_items.append(current_item)
        
        return work_items

    def _is_related(self, event: dict, item: WorkItem) -> bool:
        """Check if an event is related to an existing work item."""
        source = event.get("source")
        payload = event.get("payload", {})
        
        if source == "git":
            for tag in item.tags:
                if tag.startswith("git:"):
                    repo = payload.get("repo_path", "")
                    if repo in tag:
                        return True
        elif source == "fs":
            event_path = payload.get("path", "")
            for tag in item.tags:
                if tag.startswith("fs:"):
                    if event_path.startswith(tag[3:]):
                        return True
        elif source == "window":
            event_app = payload.get("app_name", "")
            for tag in item.tags:
                if tag.startswith("window:"):
                    if event_app in tag:
                        return True
        
        return False

    def get_work_items_for_day(self, day: Optional[str] = None) -> list[WorkItem]:
        """Get work items for a specific day."""
        from datetime import date
        
        if day:
            target_date = date.fromisoformat(day)
        else:
            target_date = date.today()
        
        from .storage import read_events
        events = read_events(target_date)
        return self.aggregate_events(events)