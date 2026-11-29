"""Privacy deny list. A denied window gets no context and no screenshot."""
import json, os, re

DEFAULTS = {
    "deny_classes": ["1password", "bitwarden", "keepassxc", "seahorse", "gnome-keyring"],
    "deny_title_regex": ["password", "bank", "paypal", "1password", "bitwarden"],
    "enabled": True,            # the master switch: false = goop is off (nothing on screen, nothing runs); the bar button stays to turn it back on
    "access": "ask",            # how much goop may do: "look" (never act), "ask" (cards for actions), "ask_all" (cards for everything); see access.py
    "tts": {                    # a goop's spoken voice; all on-device, nothing leaves the machine
        "enabled": True,
        "engine": "piper",
        "model": "en_US-libritts_r-medium",
        "speakers": [0, 112, 233, 358, 471, 590, 702, 815],   # Piper speaker ids; each goop's personality seed picks one
        "speed": 0.94,          # 1.0 = Piper's natural pace; lower is slower
        "pause_ms": 220,        # silence between sentences
        "max_chars": 420,       # longer replies are cut at a sentence boundary
    },
    "explainers": "offer",      # 3D lessons: "offer" (a card asks first), "auto" (just build it), "never"; see access.py
    "explain_outline_effort": "medium",   # how hard the model thinks while planning a lesson (low|medium|high); thinking is most of the waiting
    "explain_part_effort": "low",         # ... and while drawing each part
    "explain_method": "auto",   # 3D lessons: "auto" draws a model sheet of the whole object and falls back to the outline method for things that are not objects; "outline" always uses the outline method
    "explain_model": "opus",    # the model that plans a lesson; a strong one writes better lessons than the quick-reply model
    "stt": {                    # voice input; all on-device, the microphone is only open while the ask box is listening
        "enabled": True,
        "engine": "moonshine",
        "model": "small",       # tiny (45 MB, fastest) | small (142 MB, recommended) | medium (269 MB, most accurate)
        "language": "en",
        "silence_ms": 1000,     # this much quiet after you speak ends the question
        "auto_send_ms": 1500,   # the heard text shows for this long, then is sent (0 = wait for Enter); typing or clicking cancels it
        "no_speech_seconds": 8, # nothing said for this long: stop listening
        "max_seconds": 30,
    },
    "young_user": False,        # true = the person may be a child: agent/prompt.py adds age-appropriate instructions (a guide for the model, not a filter)
    "providers": {},            # extra OpenAI-compatible endpoints by name; see agent/registry.py
    "setup_version": 0,         # 0 until the first-run setup card has been finished or skipped; set back to 0 to run it again (panel: Run setup again)
    "animations": "full",       # "full" liquid wobble + jelly + drips, "reduced" plain round goops (blink + gaze), "off" static, no gaze process
    "provider": "claude",       # which agent the goops are
    "model": "haiku",           # provider-specific model name; quick replies suit a small, fast model
}
PATH = os.path.expanduser("~/.config/goop/config.json")


def load():
    cfg = dict(DEFAULTS)
    try:
        with open(PATH) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    from . import migrate        # an older config is brought up to date in memory every time it is read; `settings.py migrate` saves the result
    return migrate.migrate(cfg)[0]


def is_enabled(cfg=None):
    cfg = load() if cfg is None else cfg
    return cfg.get("enabled") is not False


def is_denied(window, cfg=None):
    cfg = cfg or load()
    cls = (window.get("class") or "").lower()
    title = window.get("title") or ""
    if any(d in cls for d in cfg["deny_classes"]):
        return True
    return any(re.search(p, title, re.I) for p in cfg["deny_title_regex"])


def is_denied_page(title, url, cfg=None):
    """The block list also covers a web page's own title and address, which the window title may not show."""
    return is_denied({"class": "", "title": f"{title or ''} {url or ''}"}, cfg)


def tts():
    """TTS settings with defaults filled in (a user config may override only some keys)."""
    return {**DEFAULTS["tts"], **load().get("tts", {})}


def stt():
    """Voice-input settings with defaults filled in (a user config may override only some keys)."""
    return {**DEFAULTS["stt"], **load().get("stt", {})}
