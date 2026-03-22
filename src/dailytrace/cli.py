"""CLI module using argparse."""
import argparse
import os
import sys
import json
from datetime import date, datetime, timedelta
from pathlib import Path

from .storage import (
    load_config, save_config, load_state, DEFAULT_BASE_DIR,
    get_log_path, clear_day, get_today_events, read_events, ensure_base_dir
)
from .agent import start_agent, stop_agent, status_agent
from .summarize import Summarizer
from .aggregator import Aggregator


def cmd_start(args):
    """Start the background agent."""
    if start_agent():
        print("DailyTrace agent started")
    else:
        print("Agent already running")
        sys.exit(1)


def cmd_stop(args):
    """Stop the background agent."""
    if stop_agent():
        print("DailyTrace agent stopped")
    else:
        print("Agent not running")
        sys.exit(1)


def cmd_status(args):
    """Show agent status."""
    status = status_agent()
    if status["running"]:
        print(f"Running since: {status['started_at']}")
    else:
        print("Not running")


def cmd_export(args):
    """Export logs for a specific day."""
    day_str = args.day or date.today().isoformat()
    
    try:
        day = date.fromisoformat(day_str)
    except ValueError:
        print(f"Invalid date format: {day_str}")
        sys.exit(1)
    
    events = read_events(day)
    
    if args.format == "json":
        print(json.dumps(events, indent=2))
    elif args.format == "jsonl":
        for event in events:
            print(json.dumps(event))
    elif args.format == "md":
        print(f"# Daily Trace - {day.isoformat()}\n")
        for event in events:
            print(f"## {event.get('source')}")
            print(json.dumps(event.get("payload"), indent=2))
            print()


def cmd_summarize(args):
    """Generate a summary."""
    summarizer = Summarizer()
    
    preview = summarizer.generate_preview(
        day=args.day,
        max_items=args.max_items or 10
    )
    
    print(preview)


def cmd_inspect(args):
    """Inspect recent log entries."""
    events = get_today_events()
    
    if not events:
        print("No events for today")
        return
    
    count = args.tail or 10
    for event in events[-count:]:
        ts = event.get("ts", "")
        source = event.get("source", "")
        payload = event.get("payload", {})
        
        if source == "git":
            msg = payload.get("commit_message", "")
            repo = payload.get("repo_path", "")
            print(f"[{ts}] git: {repo} - {msg[:50]}")
        elif source == "fs":
            path = payload.get("path", "")
            print(f"[{ts}] fs: {path}")
        elif source == "window":
            app = payload.get("app_name", "")
            title = payload.get("window_title", "")
            print(f"[{ts}] window: {app} - {title[:50]}")


def cmd_config_set(args):
    """Set a config value."""
    config = load_config()
    
    if "." in args.key:
        keys = args.key.split(".")
        current = config
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        current[keys[-1]] = args.value
    else:
        if args.key in ("repos", "watch_dirs", "exclude_apps", "exclude_paths"):
            config[args.key] = args.value.split(",")
        elif args.key in ("window_sample_interval_s", "aggregate_window_minutes", "git_poll_interval_s"):
            config[args.key] = int(args.value)
        else:
            config[args.key] = args.value
    
    save_config(config)
    print(f"Set {args.key} = {args.value}")


def cmd_config_get(args):
    """Get a config value."""
    config = load_config()
    
    if "." in args.key:
        keys = args.key.split(".")
        current = config
        for k in keys:
            if k in current:
                current = current[k]
            else:
                print(f"Key not found: {args.key}")
                return
        print(json.dumps(current, indent=2))
    else:
        value = config.get(args.key)
        if value is not None:
            print(json.dumps(value, indent=2))
        else:
            print(f"Key not found: {args.key}")


def cmd_plugin(args):
    """Enable or disable a plugin."""
    config = load_config()
    plugin_name = args.plugin
    
    if plugin_name not in ("git", "window", "fs"):
        print(f"Unknown plugin: {plugin_name}")
        sys.exit(1)
    
    if "plugins" not in config:
        config["plugins"] = {}
    
    enabled = args.action == "enable"
    config["plugins"][plugin_name] = enabled
    
    save_config(config)
    print(f"Plugin {plugin_name} {'enabled' if enabled else 'disabled'}")


def cmd_clear(args):
    """Clear logs for a specific day."""
    if args.all:
        for f in Path(load_config()["log_dir"]).glob("*.jsonl"):
            f.unlink()
        print("Cleared all logs")
        return
    
    day_str = args.day or date.today().isoformat()
    
    try:
        day = date.fromisoformat(day_str)
    except ValueError:
        print(f"Invalid date format: {day_str}")
        sys.exit(1)
    
    clear_day(day)
    print(f"Cleared logs for {day.isoformat()}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="dailytrace",
        description="DailyTrace - Activity tracking and daily summary tool"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    start_parser = subparsers.add_parser("start", help="Start the background agent")
    start_parser.set_defaults(func=cmd_start)

    stop_parser = subparsers.add_parser("stop", help="Stop the background agent")
    stop_parser.set_defaults(func=cmd_stop)

    status_parser = subparsers.add_parser("status", help="Show agent status")
    status_parser.set_defaults(func=cmd_status)

    export_parser = subparsers.add_parser("export", help="Export logs")
    export_parser.add_argument("--day", help="Date (YYYY-MM-DD)")
    export_parser.add_argument("--format", choices=["json", "jsonl", "md"], default="json")
    export_parser.add_argument("--out", help="Output file")
    export_parser.set_defaults(func=cmd_export)

    summarize_parser = subparsers.add_parser("summarize", help="Generate summary")
    summarize_parser.add_argument("--day", help="Date (YYYY-MM-DD)")
    summarize_parser.add_argument("--max-items", type=int, help="Maximum items")
    summarize_parser.add_argument("--preview", action="store_true", help="Show preview")
    summarize_parser.set_defaults(func=cmd_summarize)

    inspect_parser = subparsers.add_parser("inspect", help="Inspect logs")
    inspect_parser.add_argument("--tail", type=int, help="Number of recent entries")
    inspect_parser.set_defaults(func=cmd_inspect)

    config_parser = subparsers.add_parser("config", help="Config management")
    config_subparsers = config_parser.add_subparsers(dest="config_action")

    config_set_parser = config_subparsers.add_parser("set", help="Set config value")
    config_set_parser.add_argument("key", help="Config key")
    config_set_parser.add_argument("value", help="Config value")
    config_set_parser.set_defaults(func=cmd_config_set)

    config_get_parser = config_subparsers.add_parser("get", help="Get config value")
    config_get_parser.add_argument("key", help="Config key")
    config_get_parser.set_defaults(func=cmd_config_get)

    plugin_parser = subparsers.add_parser("plugin", help="Plugin management")
    plugin_parser.add_argument("action", choices=["enable", "disable"])
    plugin_parser.add_argument("plugin", help="Plugin name (git, window, fs)")
    plugin_parser.set_defaults(func=cmd_plugin)

    clear_parser = subparsers.add_parser("clear", help="Clear logs")
    clear_parser.add_argument("--day", help="Date (YYYY-MM-DD)")
    clear_parser.add_argument("--all", action="store_true", help="Clear all logs")
    clear_parser.set_defaults(func=cmd_clear)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()