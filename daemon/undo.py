#!/usr/bin/env python3
"""undo.py <undo-id>   (called by the shell when you click Undo). The click is the user's own choice, so no approval card."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import actions  # noqa: E402

try:
    restored, total = actions.undo_by_id(sys.argv[1])
    print(json.dumps({"restored": restored, "total": total}))
except (actions.ActionError, OSError) as e:
    print(json.dumps({"error": str(e)}))
