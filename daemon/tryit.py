#!/usr/bin/env python3
"""Ask the chosen AI "What can you do?" for the setup card. Prints one line of JSON: {ok, state, message}."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import tryit  # noqa: E402

if __name__ == "__main__":
    print(json.dumps(tryit.ask()), flush=True)
