"""The last setup page's "Ask Goop": one fixed question to the chosen AI, with no tools and nothing from any window."""
import json, subprocess

from . import config, private, readiness
from .agent import prompt, registry
from .agent.base import AgentRequest

QUESTION = "What can you do?"
ABOUT = ("You are Goop, a small helper that sits on the windows of the user's computer. When asked you can look at a window and explain "
         "what is in it, and, only after the user approves, type a command in a terminal or move files. "
         "Answer in at most two short sentences, in plain words.")


def system(cfg):
    return ABOUT + ("\n" + prompt.YOUNG_USER if cfg.get("young_user") is True else "")


def _claude(cfg, run):
    private.makedirs(readiness.RUN_DIR)
    cmd = ["claude", "-p", "--model", cfg.get("model") or "haiku", "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--setting-sources", "", "--system-prompt", system(cfg)]
    try:
        r = run(cmd, input=QUESTION, capture_output=True, text=True, timeout=readiness.TEST_TIMEOUT, cwd=readiness.RUN_DIR)
        d = json.loads(r.stdout)
    except subprocess.TimeoutExpired:
        return readiness.explain("timeout")
    except (OSError, subprocess.SubprocessError):
        return readiness.explain("")
    except ValueError:
        return readiness.explain(r.stderr or r.stdout)
    text = str(d.get("result") or "").strip()
    return readiness.explain(text) if d.get("is_error") or not text else readiness.result("ok", text)


def _server(cfg, provider):
    provider.offer_tools = False
    req = AgentRequest(command=QUESTION, packet={}, window_address="0x0", system=system(cfg), prompt=QUESTION)
    for ev in provider.run(req):
        if ev["type"] == "done" and str(ev.get("text") or "").strip():
            return readiness.result("ok", ev["text"].strip())
        if ev["type"] == "error":
            return readiness.explain(ev.get("message"))
    return readiness.explain("")


def ask(run=subprocess.run):
    """-> {ok, state, message}: the AI's answer, or why there is none, worded for the person setting Goop up."""
    cfg = config.load()
    if cfg.get("provider", "claude") == "claude":
        return readiness.for_setup(_claude(cfg, run))
    try:
        provider = registry.get()
    except ValueError:
        return readiness.for_setup(readiness.HALF_SET_UP)
    return readiness.for_setup(_server(cfg, provider))
