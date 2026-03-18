import time
from typing import List

# Minimal stub for git collector

def scan_repos(repos: List[str]):
    # In real implementation, iterate repos and detect new commits
    events = []
    for r in repos:
        events.append({
            'id': 'stub-'+r,
            'ts': time.time(),
            'source': 'git',
            'payload': {
                'repo_path': r,
                'summary': 'stub commit summary'
            }
        })
    return events
