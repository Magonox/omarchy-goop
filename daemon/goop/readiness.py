"""Is the AI really ready? Installed, signed in (or the key accepted, the server answering) and, when asked, answering a tiny question.

`check()` is free and quick, so the setup checklist runs it every time. `test()` asks the model for one word, which uses the plan or key, so it only
runs when a person presses "Test it". Messages are plain sentences for someone who does not program. Nothing about the account is kept or shown:
`claude auth status` also reports the email address and organisation, and only its yes/no is read."""
import json, os, shutil, subprocess, urllib.error, urllib.request

from . import private

RUN_DIR = os.path.expanduser("~/.cache/goop/run")
STATUS_TIMEOUT = 15
TEST_TIMEOUT = 60


def result(state, message):
    return {"ok": state == "ok", "state": state, "message": message}


OK = result("ok", "The AI is ready.")
MISSING = result("missing", "Claude is not installed yet. Ask a grown-up to install Claude Code.")
SIGNED_OUT = result("signed_out", "Claude is installed, but nobody is signed in. Ask a grown-up to sign in.")
NO_KEY = result("not_configured", "The AI service needs a key, and Goop does not have it. Ask a grown-up to add it.")
HALF_SET_UP = result("not_configured", "The AI chosen for Goop is not fully set up. Ask a grown-up to finish setting it up.")
UNCHECKED = result("unknown", "Goop could not check whether Claude is signed in. Press Test it to try it.")


# The messages above are for everyday use, where a child may be the one reading. On the setup screens the parent reads them.
SETUP_WORDS = {
    "Claude is not installed yet. Ask a grown-up to install Claude Code.": "Claude is not installed yet. Install it first.",
    "Claude is installed, but nobody is signed in. Ask a grown-up to sign in.": "Claude is installed, but not signed in. Sign in first.",
    "The AI service needs a key, and Goop does not have it. Ask a grown-up to add it.": "The AI service needs a key. Add it first.",
    "The AI chosen for Goop is not fully set up. Ask a grown-up to finish setting it up.": "The AI chosen for Goop is not fully set up.",
    "The AI service did not accept the key. Ask a grown-up to check it.": "The AI service did not accept the key. Check it and try again.",
    "The AI program on this computer is not running. Ask a grown-up to start it.": "The AI program on this computer is not running. Start it first.",
    "The AI says you are not signed in, or the key is wrong. Ask a grown-up to check.": "The AI says you are not signed in, or the key is wrong. Check it and try again.",
    "The AI says it has been used too much for now, or needs paying. Ask a grown-up, or try later.": "The AI says it has been used too much for now, or needs paying. Check your account, or try later.",
    "The AI does not know the chosen model. Ask a grown-up to check the settings.": "The AI does not know the chosen model. Check the model in the settings.",
    "The AI did not answer properly. Try again, or ask a grown-up.": "The AI did not answer properly. Try again.",
}


def for_setup(found):
    """The same result, worded for the person setting Goop up."""
    return {**found, "message": SETUP_WORDS.get(found["message"], found["message"])}


# ---- the quick check ----

def check_claude(which=shutil.which, run=subprocess.run):
    if not which("claude"):
        return MISSING
    try:
        r = run(["claude", "auth", "status", "--json"], capture_output=True, text=True, timeout=STATUS_TIMEOUT, stdin=subprocess.DEVNULL)
        logged_in = json.loads(r.stdout)["loggedIn"]            # exits 1 when signed out, and still prints the answer
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return UNCHECKED
    return OK if logged_in is True else SIGNED_OUT if logged_in is False else UNCHECKED


def check_server(provider, urlopen=urllib.request.urlopen):
    """An OpenAI-compatible service or a local server: settings complete, reachable, key accepted. Listing models costs nothing."""
    problem = provider.problem()                                # names settings and files: too technical for the bubble
    if problem:
        return NO_KEY if "API key" in problem else HALF_SET_UP
    key = provider.api_key()
    req = urllib.request.Request(provider.base_url + "/models", headers={"Authorization": "Bearer " + key} if key else {})
    try:
        with urlopen(req, timeout=4):
            return OK
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return result("bad_key", "The AI service did not accept the key. Ask a grown-up to check it.")
        if e.code == 404:
            return OK                                           # some servers have no model list; Test it settles it
        return result("unreachable", "The AI service is having trouble. Try again in a little while.")
    except (urllib.error.URLError, OSError, ValueError):
        if getattr(provider, "local", False):
            return result("unreachable", "The AI program on this computer is not running. Ask a grown-up to start it.")
        return result("unreachable", "Goop cannot reach the AI. Check the internet, or that the AI program on this computer is running.")


def check(name, provider=None):
    if name == "claude":
        return check_claude()
    if provider is None:
        return result("not_configured", f"The AI called {name!r} is not set up.")
    return check_server(provider)


# ---- the real question ----

def explain(detail):
    """A raw error from a model -> a plain result."""
    d = (detail or "").lower()
    if "claude cli was not found" in d:
        return MISSING
    if any(w in d for w in ("/login", "log in", "logged in", "authenticat", "401", "api key", "oauth")):
        return result("signed_out", "The AI says you are not signed in, or the key is wrong. Ask a grown-up to check.")
    if any(w in d for w in ("429", "rate limit", "usage limit", "quota", "credit", "billing")):
        return result("limit", "The AI says it has been used too much for now, or needs paying. Ask a grown-up, or try later.")
    if any(w in d for w in ("took too long", "timed out", "timeout")):
        return result("slow", "The AI took too long to answer. Try again.")
    if any(w in d for w in ("cannot reach", "connection", "network", "resolve", "unreachable")):
        return result("unreachable", "Goop cannot reach the AI. Check the internet.")
    if "model" in d and any(w in d for w in ("not found", "404", "not exist", "invalid")):
        return result("bad_model", "The AI does not know the chosen model. Ask a grown-up to check the settings.")
    return result("error", "The AI did not answer properly. Try again, or ask a grown-up.")


def test_claude(model="haiku", run=subprocess.run):
    quick = check_claude(run=run)
    if quick["state"] in ("missing", "signed_out"):
        return quick
    private.makedirs(RUN_DIR)
    cmd = ["claude", "-p", "--model", model or "haiku", "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--strict-mcp-config", "--setting-sources", "", "--system-prompt", "Reply with the single word OK."]
    try:
        r = run(cmd, input="Are you there?", capture_output=True, text=True, timeout=TEST_TIMEOUT, cwd=RUN_DIR)
        d = json.loads(r.stdout)
    except subprocess.TimeoutExpired:
        return explain("timeout")
    except (OSError, subprocess.SubprocessError):
        return explain("")
    except ValueError:
        return explain(r.stderr or r.stdout)
    if d.get("is_error") or not str(d.get("result") or "").strip():
        return explain(str(d.get("result") or ""))
    return result("ok", "It works! The AI answered.")


def test_server(provider):
    quick = check_server(provider)
    if not quick["ok"]:
        return quick
    from .agent.base import AgentRequest
    provider.timeout = min(provider.timeout, TEST_TIMEOUT * 3 if getattr(provider, "local", False) else TEST_TIMEOUT)      # a first load is slow
    req = AgentRequest(command="hi", packet={}, window_address="0x0", system="Reply with the single word OK. Use no tools.", prompt="Are you there?")
    for ev in provider.run(req):
        if ev["type"] == "done" and str(ev.get("text") or "").strip():
            return result("ok", "It works! The AI answered.")
        if ev["type"] == "error":
            return explain(ev.get("message"))
    return explain("")


def test(name, provider=None, model=None):
    if name == "claude":
        return test_claude(model)
    return test_server(provider) if provider is not None else check(name)
