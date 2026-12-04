#!/usr/bin/env python3
"""Install an extra for the setup card:   install.py voice|pagereader
Prints JSON lines: {"type": "progress", "message"} while it works, then {"type": "done", "ok", "message"}."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import installer  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in installer.EXTRAS:
        sys.exit("usage: install.py " + "|".join(installer.EXTRAS))
    installer.run(sys.argv[1], lambda ev: print(json.dumps(ev), flush=True))
