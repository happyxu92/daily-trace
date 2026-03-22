"""Entry point for dailytrace CLI."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dailytrace.cli import main

if __name__ == "__main__":
    main()