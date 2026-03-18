#!/usr/bin/env python3
"""dailyctl - CLI entrypoint (skeleton)"""
import argparse
from .config import load_config

def main():
    parser = argparse.ArgumentParser(prog='dailyctl')
    sub = parser.add_subparsers(dest='cmd')

    sub.add_parser('install')
    sub.add_parser('start')
    sub.add_parser('stop')
    sub.add_parser('status')
    sub.add_parser('export')
    sub.add_parser('summarize')

    args = parser.parse_args()
    cfg = load_config()

    if args.cmd == 'install':
        print('install: create config and LaunchAgent (TODO)')
    elif args.cmd == 'start':
        print('start agent (TODO)')
    elif args.cmd == 'stop':
        print('stop agent (TODO)')
    elif args.cmd == 'status':
        print('status (TODO)')
    elif args.cmd == 'export':
        print('export (TODO)')
    elif args.cmd == 'summarize':
        print('summarize (TODO)')
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
