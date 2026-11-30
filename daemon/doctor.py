#!/usr/bin/env python3
"""Print what goop needs and what is missing, as JSON: {"checks": [...], "providers": [...]}."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import config, doctor, readiness  # noqa: E402
from goop.agent import registry  # noqa: E402

active = config.load().get("provider", "claude")
provs = doctor.providers(registry, active)
# the active AI is really checked (signed in, reachable), not only "a program with that name exists"
try:
    ready = readiness.check(active, None if active == "claude" else registry.get(active))
except ValueError as e:
    ready = readiness.result("not_configured", str(e))
problem = None if ready["ok"] else readiness.for_setup(ready)["message"]      # the parent reads the checklist
for p in provs:
    if p["active"]:
        p["ready"], p["problem"] = ready["ok"], problem or ""
print(json.dumps({"checks": doctor.checks(active, problem), "providers": provs, "active": active}))
