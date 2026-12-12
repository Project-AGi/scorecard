#!/usr/bin/env python3
"""Web-Game v3 restaurant runner (thin wrapper; protocol in ../README.md)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from webgame_eval import main

if __name__ == "__main__":
    main(game="restaurant")
