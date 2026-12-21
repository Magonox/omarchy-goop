#!/usr/bin/env python3
"""Connect an AI for the setup. Every answer is one line of JSON.

  connect.py choices                                the AI choices, with local programs that are running
  connect.py models NAME [--address URL] [--stdin]  the models a choice offers
  connect.py use NAME [--model M] [--address URL] [--vision] [--stdin]
                                                    test it and, only if it answers, make goops use it
  connect.py status claude|ollama                   the steps of "Ask a grown-up" and which are done
  connect.py open claude|ollama STEP                the terminal window behind a step's button
  connect.py download                               fetch the local model; one JSON line per bit of progress

With --stdin a key is read as one JSON line {"key": "..."}: keys are never command-line arguments, which others can read."""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import connect  # noqa: E402


def read_key(stdin):
    try:
        key = json.loads(stdin.readline()).get("key")
    except (ValueError, AttributeError):
        raise ValueError("the key did not arrive on stdin") from None
    return key if isinstance(key, str) and key.strip() else None


def main(argv=None, stdin=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("choices", "models", "use", "status", "open", "download"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("step", nargs="?")
    ap.add_argument("--model")
    ap.add_argument("--address")
    ap.add_argument("--vision", action="store_true", default=None)
    ap.add_argument("--stdin", action="store_true")
    a = ap.parse_args(argv)
    if a.what == "download":
        return connect.download(lambda ev: print(json.dumps(ev), flush=True))
    if a.what != "choices" and not a.name:
        ap.error("which choice? one of: " + ", ".join(connect.PRESETS))
    try:
        key = read_key(stdin or sys.stdin) if a.stdin else None
        if a.what == "choices":
            out = {"ok": True, "choices": connect.choices()}
        elif a.what == "status":
            out = connect.status(a.name)
        elif a.what == "open":
            out = connect.open_terminal(a.name, a.step)
        elif a.what == "models":
            out = connect.list_models(a.name, key, a.address)
        else:
            out = connect.use(a.name, key, a.model, a.address, a.vision)
    except ValueError as e:
        out = connect.fail(str(e))
    except Exception as e:                     # never a traceback: it could quote what was being sent
        out = connect.fail(f"Something went wrong ({type(e).__name__}). Try again, or ask a grown-up.")
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
