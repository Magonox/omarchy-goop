"""Connect an AI by clicking: what the choices are, which local programs are running, and switching over.

Nothing changes unless the new choice really answers: the key is held in a temporary file for the test, and only a success
writes the key file (0600) and the config. A key is read from stdin by daemon/connect.py, never taken from the command line,
and is never printed or logged."""
import json, os, re, shutil, subprocess, urllib.error, urllib.parse, urllib.request

from . import config, private, readiness, settings
from .agent.openai_compat import THIS_COMPUTER, OpenAICompatProvider
from .presets import PRESETS

KEY_DIR = os.path.expanduser("~/.config/goop/keys")
SOON = "Coming soon. For now choose Claude, or an AI on this computer."
OURS = "goop-"                      # model variants Goop makes for itself; not offered as choices
CONTEXT = 16384                     # Ollama's own default (4096) is too small for Goop's instructions, tools and a window's text


def fail(message, **more):
    return {"ok": False, "message": message, **more}


def key_path(name):
    return os.path.join(KEY_DIR, name)


def entry(name):
    """The saved providers entry for a choice, or {}."""
    found = (config.load().get("providers") or {}).get(name)
    return found if isinstance(found, dict) else {}


def address_of(name, address=None):
    return (address or entry(name).get("base_url") or PRESETS[name]["base_url"]).strip().rstrip("/")


def address_problem(url, with_key):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return "That address does not look right. It should start with http:// or https://."
    if with_key and parts.scheme == "http" and parts.hostname not in THIS_COMPUTER:
        return "A key can only be sent to an address that starts with https://."
    return None


def clean_key(key):
    """The pasted key without surrounding space, or ValueError."""
    key = (key or "").strip()
    if not key or len(key) > 500 or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("That does not look like a key. Copy it again and paste only the key.")
    return key


def models(url, key=None, urlopen=urllib.request.urlopen, timeout=4):
    """-> the model names the service lists. Raises OSError / ValueError when it cannot be asked."""
    req = urllib.request.Request(url + "/models", headers={"Authorization": "Bearer " + key} if key else {})
    with urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return sorted(m["id"] for m in data.get("data", []) if isinstance(m, dict) and isinstance(m.get("id"), str) and not m["id"].startswith(OURS))


def saved_key(name, url):
    """The key already stored for a choice, only for the address it was given for: it is never sent anywhere else."""
    old = entry(name)
    if url != (old.get("base_url") or PRESETS[name]["base_url"]).rstrip("/"):
        return None
    if old.get("api_key_env"):
        return os.environ.get(old["api_key_env"]) or None
    try:
        with open(os.path.expanduser(old.get("api_key_file") or key_path(name))) as f:
            return f.read().strip() or None
    except OSError:
        return None


def choices(urlopen=urllib.request.urlopen):
    """What the setup shows: every preset, which one is in use, and for local programs whether they are running."""
    active = config.load().get("provider", "claude")
    out = []
    for name, p in PRESETS.items():
        item = {"id": name, **p, "active": name == active, "saved": bool(entry(name)), "model": entry(name).get("model", "")}
        if p["kind"] == "local":
            try:
                item.update(running=True, models=models(address_of(name), urlopen=urlopen, timeout=1))
            except (OSError, ValueError, AttributeError):
                item.update(running=False, models=[])
        out.append(item)
    return out


def list_models(name, key=None, address=None, urlopen=urllib.request.urlopen):
    if name in PRESETS and PRESETS[name]["status"] == "soon":
        return fail(SOON, models=[])
    if name not in PRESETS or name == "claude":
        return fail("There is no model list for that choice.", models=[])
    url = address_of(name, address)
    key = key or saved_key(name, url)
    problem = address_problem(url, bool(key))
    if problem:
        return fail(problem, models=[])
    try:
        found = models(url, key, urlopen=urlopen)
    except urllib.error.HTTPError as e:
        why = "The AI service did not accept the key." if e.code in (401, 403) else "The AI service would not list its models."
        return fail(why, models=[])
    except (OSError, ValueError, AttributeError):
        return fail("Goop cannot reach the AI. Check the internet, or that the AI program on this computer is running.", models=[])
    return {"ok": True, "message": "", "models": found}


def prepare_ollama(url, model, urlopen=urllib.request.urlopen):
    """Make (or refresh) a variant of the model with enough room for Goop. -> its name. Raises OSError / ValueError."""
    name = OURS + re.sub(r"[^a-z0-9._-]+", "-", model.lower().removesuffix(":latest"))
    body = {"model": name, "from": model, "parameters": {"num_ctx": CONTEXT}, "stream": False}
    req = urllib.request.Request(url.removesuffix("/v1") + "/api/create", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=120) as r:
        if json.load(r).get("status") != "success":
            raise ValueError("not created")
    return name


# ---- the "Choose the AI" page: one step at a time, each with one button ----
LOCAL_MODEL = "qwen3.5:2b-q4_K_M"          # the only local model tried with Goop so far
NEEDED_SPACE = 5 * 10**9
LAUNCHER = "omarchy-launch-floating-terminal-with-presentation"


def ollama_package(which=shutil.which):
    """The same choice Omarchy's own menu makes."""
    return "ollama-cuda" if which("nvidia-smi") else "ollama-rocm" if which("rocminfo") else "ollama"


def command_for(choice, step, which=shutil.which):
    """The terminal command behind a button, or None. Fixed text only: nothing a person typed goes into it. The password is
    typed into the terminal; Goop never sees it."""
    return {("claude", "install"): "omarchy-pkg-add claude-code",
            ("claude", "signin"): "claude auth login --claudeai",
            ("ollama", "install"): "omarchy-pkg-add " + ollama_package(which),
            ("ollama", "start"): "sudo systemctl enable --now ollama"}.get((choice, step))


def open_terminal(choice, step, which=shutil.which, popen=subprocess.Popen):
    command = command_for(choice, step, which)
    if not command:
        return fail("There is no such step.")
    if not which(LAUNCHER):
        return fail("Goop could not open the window for this. Open a terminal and run: " + command)
    popen([LAUNCHER, command], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"ok": True, "message": ""}


def _step(sid, label, done, button, password=False, terminal=False):
    return {"id": sid, "label": label, "done": bool(done), "button": button, "password": password, "terminal": terminal}


def status(choice, which=shutil.which, check_claude=readiness.check_claude, urlopen=urllib.request.urlopen):
    """The steps for a choice and which are already done. "Test it" is always last and is never assumed."""
    test = _step("test", "Test it", False, "Test it")
    if choice == "claude":
        installed = bool(which("claude"))
        steps = [_step("install", "Install Claude", installed, "Install", password=True, terminal=True),
                 _step("signin", "Sign in", installed and check_claude()["ok"], "Sign in", terminal=True), test]
    elif choice == "ollama":
        installed, found = bool(which("ollama")), None
        if installed:
            try:
                found = models(address_of("ollama"), urlopen=urlopen, timeout=2)
            except (OSError, ValueError, AttributeError):
                found = None
        steps = [_step("install", "Install Ollama", installed, "Install", password=True, terminal=True),
                 _step("start", "Start it", found is not None, "Start", password=True, terminal=True),
                 _step("download", "Download the model (about 2 GB)", found is not None and LOCAL_MODEL in found, "Download"), test]
    else:
        return fail("That is not one of the choices.", steps=[])
    # already the AI in use, and its steps (all but the test) done: the card lets the person go on without a new test
    connected = config.load().get("provider", "claude") == choice and all(s["done"] for s in steps[:2])
    return {"ok": True, "message": "", "choice": choice, "model": LOCAL_MODEL if choice == "ollama" else "", "steps": steps,
            "connected": connected}


def download(say, urlopen=urllib.request.urlopen, free=None):
    """Fetch the local model through Ollama, calling say() with {"type": "progress", "message"} and one {"type": "done", ...}."""
    def done(ok, message):
        say({"type": "done", "ok": ok, "message": message})
    if free is None:
        free = shutil.disk_usage("/var/lib" if os.path.isdir("/var/lib") else "/").free
    if free < NEEDED_SPACE:
        return done(False, "There is not enough free space for the download. Make room, then try again.")
    url = address_of("ollama").removesuffix("/v1") + "/api/pull"
    req = urllib.request.Request(url, data=json.dumps({"model": LOCAL_MODEL, "stream": True}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    say({"type": "progress", "message": "Starting the download..."})
    last = None
    try:
        with urlopen(req, timeout=120) as r:
            for line in r:
                d = json.loads(line)
                if d.get("error"):
                    break
                if d.get("status") == "success":
                    return done(True, "Downloaded.")
                total, got = d.get("total"), d.get("completed")
                if total and got is not None and total > 10**8:      # the small files that go with the model would make it jump about
                    percent = int(got * 100 / total)
                    if percent != last:
                        last = percent
                        say({"type": "progress", "message": f"Downloading: {percent}% of {total / 1e9:.1f} GB"})
    except (OSError, ValueError, AttributeError):
        pass
    done(False, "The download did not finish. Check the internet, then press Try again.")


def use_claude(test=readiness.test_claude):
    result = readiness.for_setup(test(config.DEFAULTS["model"]))
    if result["ok"]:
        settings.set_value("provider", "claude")
    return result


def use(name, key=None, model=None, address=None, vision=None, test=readiness.test_server, urlopen=urllib.request.urlopen,
        prepare=prepare_ollama):
    """Try a choice and, only if it answers, save it and make it the one goops use. -> {ok, message, ...}"""
    if name not in PRESETS:
        return fail("That is not one of the choices.")
    if name == "claude":
        return use_claude()
    if PRESETS[name]["status"] == "soon":
        return fail(SOON)
    p, old = PRESETS[name], entry(name)
    url = address_of(name, address)
    try:
        key = clean_key(key) if key is not None else None
    except ValueError as e:
        return fail(str(e))
    stored = None if key else saved_key(name, url)
    problem = address_problem(url, bool(key or stored))
    if problem:
        return fail(problem)
    had_key = old.get("api_key_file") or old.get("api_key_env")
    if key is None and had_key and old.get("base_url") and url != old["base_url"].rstrip("/"):
        return fail("The address changed, so paste the key again.")
    if p["kind"] == "online" and not (key or stored):
        return fail("This service needs a key. Paste it first.")
    model = (model or old.get("model") or "").strip()
    if not model:
        found = list_models(name, key, url, urlopen=urlopen)
        if not found["ok"]:
            return found
        if len(found["models"]) != 1:
            return fail("Choose which model to use." if found["models"] else "That AI has no model yet. Download one first.",
                        models=found["models"])
        model = found["models"][0]

    if name == "ollama" and not model.startswith(OURS):
        try:
            model = prepare(url, model)
        except (OSError, ValueError, AttributeError):
            return fail("Goop could not prepare that model. Check that Ollama is running and the model is downloaded.")
    new = {**old, "base_url": url, "model": model}
    if vision is not None:
        new["vision"] = bool(vision)
    trial = None
    if key is not None:
        private.makedirs(KEY_DIR)
        os.chmod(KEY_DIR, 0o700)
        trial = key_path(name) + ".new"
        with private.open_file(trial) as f:
            f.write(key + "\n")
        new.pop("api_key_env", None)
        new["api_key_file"] = trial
    elif stored and not had_key:
        new["api_key_file"] = key_path(name)
    try:
        result = readiness.for_setup(test(OpenAICompatProvider(name, new)))
        if not result["ok"]:
            return result
        if trial:
            os.replace(trial, key_path(name))
            new["api_key_file"] = key_path(name)
        settings.set_value("providers." + name, json.dumps(new))
        settings.set_value("provider", name)
        return result
    finally:
        if trial and os.path.exists(trial):
            os.remove(trial)
