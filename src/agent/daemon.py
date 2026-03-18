import os
import sys
import time
import threading
from pathlib import Path

PID_FILE = Path.home() / '.dailytrace' / 'agent.pid'


def start_foreground(run_seconds=5):
    print('Starting agent in foreground (demo)')
    try:
        for i in range(run_seconds):
            print(f'agent running... {i+1}/{run_seconds}')
            time.sleep(1)
    except KeyboardInterrupt:
        print('Interrupted')
    print('Agent exiting')


def start_daemon():
    os.makedirs(PID_FILE.parent, exist_ok=True)
    pid = os.getpid()
    PID_FILE.write_text(str(pid))
    print(f'Wrote PID {pid} to {PID_FILE}')
    # For demo, just sleep
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        PID_FILE.unlink(missing_ok=True)


def stop_daemon():
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text())
        print(f'Stopping PID {pid} (not actually killing in demo)')
        PID_FILE.unlink(missing_ok=True)
    else:
        print('No PID file found')
