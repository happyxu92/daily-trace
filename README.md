# DailyTrace

Activity tracking and daily summary tool for developers.

## Installation

```bash
cd /root/code/daily-trace
pip install -e .
```

Or run directly without installation:

```bash
python3 src/main.py <command>
```

## Quick Start

```bash
# Start the background agent
dailytrace start

# Check status
dailytrace status

# View today's events
dailytrace inspect --tail 20

# Generate daily summary preview
dailytrace summarize --preview

# Export logs
dailytrace export --format json
```

## Commands

- `start` - Start the background agent
- `stop` - Stop the background agent
- `status` - Show agent status
- `export` - Export logs (--day YYYY-MM-DD, --format json|jsonl|md)
- `summarize` - Generate summary (--day YYYY-MM-DD, --preview, --max-items N)
- `inspect` - Inspect recent log entries (--tail N)
- `config set <key> <value>` - Set configuration
- `config get <key>` - Get configuration
- `plugin enable/disable <git|window|fs>` - Enable/disable plugins
- `clear` - Clear logs (--day YYYY-MM-DD, --all)

## Configuration

Default config stored in `~/.dailytrace/config.json`:

```json
{
  "log_dir": "~/.dailytrace/logs",
  "watch_dirs": ["~/projects", "~/Documents"],
  "watch_extensions": [".md", ".py", ".js", ".go", ".rs", ".txt"],
  "repos": [],
  "window_sample_interval_s": 15,
  "aggregate_window_minutes": 30,
  "git_poll_interval_s": 60,
  "exclude_apps": ["1Password", "Keychain Access"],
  "exclude_paths": ["/Users"],
  "plugins": {
    "git": true,
    "window": true,
    "fs": true
  }
}
```

## Collectors

- **Git**: Polls configured repositories for new commits (default 60s interval)
- **FS**: Polls watched directories for file changes (default 5s interval)
- **Window**: Samples active window title (macOS only, default 15s interval)

## Data Storage

- Config: `~/.dailytrace/config.json`
- State: `~/.dailytrace/state.json`
- Logs: `~/.dailytrace/logs/YYYY-MM-DD.jsonl`

## Testing

```bash
python3 -m pytest tests/ -v
```

## License

MIT