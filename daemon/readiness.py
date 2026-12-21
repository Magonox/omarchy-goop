#!/usr/bin/env python3
"""readiness.py [--test]   Is the active AI ready? Prints {"ok", "state", "message"}. --test also asks it one tiny question (uses the plan or key)."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import config, readiness  # noqa: E402
from goop.agent import registry  # noqa: E402

cfg = config.load()
name = cfg.get("provider", "claude")
try:
    provider = None if name == "claude" else registry.get(name)
    out = readiness.test(name, provider, cfg.get("model")) if "--test" in sys.argv[1:] else readiness.check(name, provider)
except ValueError as e:
    out = readiness.result("not_configured", str(e))
print(json.dumps(out))
