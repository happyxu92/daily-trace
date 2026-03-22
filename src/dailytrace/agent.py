"""Background agent module for running collectors."""
import os
import signal
import threading
import time
from typing import Optional

from .storage import load_config, load_state, save_state
from .collect import GitCollector, FSCollector, WindowCollector


class Agent:
    """Background agent for running collectors."""

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._collectors = []
        self._stop_event = threading.Event()

    def start(self) -> bool:
        """Start the background agent."""
        if self._running:
            return False

        config = load_config()
        
        if config.get("plugins", {}).get("git", True):
            git_interval = config.get("git_poll_interval_s", 60)
            self._collectors.append(("git", GitCollector(poll_interval=git_interval)))
        
        if config.get("plugins", {}).get("fs", True):
            self._collectors.append(("fs", FSCollector(poll_interval=5)))
        
        if config.get("plugins", {}).get("window", True):
            window_interval = config.get("window_sample_interval_s", 15)
            self._collectors.append(("window", WindowCollector(sample_interval=window_interval)))

        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        state = load_state()
        state["running"] = True
        state["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        save_state(state)

        return True

    def stop(self) -> bool:
        """Stop the background agent."""
        if not self._running:
            return False

        self._stop_event.set()
        self._running = False
        
        if self._thread:
            self._thread.join(timeout=5)

        state = load_state()
        state["running"] = False
        save_state(state)

        self._collectors = []
        return True

    def is_running(self) -> bool:
        """Check if the agent is running."""
        return self._running

    def _run_loop(self):
        """Main run loop for the agent."""
        config = load_config()
        intervals = {
            "git": config.get("git_poll_interval_s", 60),
            "fs": 5,
            "window": config.get("window_sample_interval_s", 15)
        }
        
        last_run = {name: 0 for name, _ in self._collectors}

        while not self._stop_event.is_set():
            current_time = time.time()
            
            for name, collector in self._collectors:
                if current_time - last_run[name] >= intervals[name]:
                    try:
                        collector.collect()
                    except Exception as e:
                        print(f"Error in {name} collector: {e}")
                    last_run[name] = current_time
            
            self._stop_event.wait(1)


_agent_instance: Optional[Agent] = None


def get_agent() -> Agent:
    """Get the global agent instance."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = Agent()
    return _agent_instance


def start_agent() -> bool:
    """Start the agent."""
    return get_agent().start()


def stop_agent() -> bool:
    """Stop the agent."""
    return get_agent().stop()


def status_agent() -> dict:
    """Get agent status."""
    state = load_state()
    return {
        "running": state.get("running", False),
        "started_at": state.get("started_at")
    }