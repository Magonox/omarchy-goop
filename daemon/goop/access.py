"""The access level: one switch for how much goop may do. Everything that decides "may I?" asks this module.

  look      see and read, never act. Typing into terminals and moving files are refused (and not even offered to the model).
  ask       the default. Actions need an approval card; plain read-only terminal commands run at once; files inside the folder the
            window shows are read at once.
  ask_all   a card before anything is sent or done: what is in the window (page text, file names, project notes), every
            screenshot, file read and folder listing, every command and move.

`read_files` and `auto_approve_safe` in the user's config still work as explicit overrides of the level (they are no longer defaults).
"""
from . import config

LEVELS = ("look", "ask", "ask_all")
DEFAULT = "ask"
LABELS = {"look": "Look only", "ask": "Ask first", "ask_all": "Ask for everything"}
DESCRIPTIONS = {
    "look": "Goop can see and read, but never change anything.",
    "ask": "Goop asks before it acts. Plain read-only commands (ls, cd, pwd) run at once.",
    "ask_all": "Goop asks before it looks at anything or does anything.",
}
ACTING = frozenset({"type_in_terminal", "move_files", "undo_last_move"})

EXPLAIN_MODES = ("offer", "auto", "never")      # 3D lessons: a card asks first / just build it / never
EXPLAIN_TOOL = "explain_in_3d"


def level(cfg=None):
    cfg = config.load() if cfg is None else cfg
    value = cfg.get("access")
    return value if value in LEVELS else DEFAULT


def policy(cfg=None):
    cfg = config.load() if cfg is None else cfg
    lv = level(cfg)
    p = {
        "level": lv,
        "act": lv != "look",                              # may it use the acting tools at all
        "auto_safe": lv == "ask",                         # run plain read-only terminal commands without a card
        "read": "ask" if lv == "ask_all" else "folder",   # "folder": inside the window's folder | "ask": a card per file | "off"
        "screenshot": "ask" if lv == "ask_all" else "auto",
        "context": "ask" if lv == "ask_all" else "auto",  # what is in the window (page text, file names, project notes)
    }
    if cfg.get("read_files") in ("folder", "ask", "off"):
        p["read"] = cfg["read_files"]
    if isinstance(cfg.get("auto_approve_safe"), bool) and p["act"]:
        p["auto_safe"] = cfg["auto_approve_safe"]
    return p


def lessons_available(cfg=None):
    """3D lessons are planned by Claude. With another AI they are off: building one would quietly use a Claude account."""
    cfg = config.load() if cfg is None else cfg
    return cfg.get("provider", "claude") == "claude"


def explainers(cfg=None):
    cfg = config.load() if cfg is None else cfg
    if not lessons_available(cfg):
        return "never"                                    # the saved choice is kept for when Claude is used again
    return cfg.get("explainers") if cfg.get("explainers") in EXPLAIN_MODES else "offer"


def allowed(names, cfg=None):
    """The tool names a model may be offered at the current level."""
    act = policy(cfg)["act"]
    lessons = explainers(cfg) != "never"
    return [n for n in names if (act or n not in ACTING) and (lessons or n != EXPLAIN_TOOL)]


LOOK_ONLY_MESSAGE = ("Goop is set to Look only, so it cannot change anything. "
                     "The user can change the access level in the Goop settings (the ghost icon in the bar).")
