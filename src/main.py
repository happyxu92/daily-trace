"""Daily Trace - simple CLI to add/view daily notes"""
import os
from datetime import date

TRACES_DIR = os.path.join(os.path.dirname(__file__), '..', 'traces')

def ensure_dir():
    os.makedirs(TRACES_DIR, exist_ok=True)


def new_trace(content: str):
    ensure_dir()
    name = date.today().isoformat() + '.md'
    path = os.path.join(TRACES_DIR, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'Wrote {path}')


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        new_trace(' '.join(sys.argv[1:]))
    else:
        print('Usage: python src/main.py "notes for today"')
