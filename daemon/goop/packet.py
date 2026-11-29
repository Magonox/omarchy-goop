"""Assemble the context packet for a dropped-on window."""
import os, time

from . import classify, config, proc, screenshot
from .adapters import browser, folder, terminal

VERSION = 1


def window_summary(w):
    return {k: w.get(k) for k in ("address", "class", "title", "pid", "at", "size", "floating")} | {"workspace": w["workspace"]["id"]}


DENIED_NOTE = "window matches the privacy deny list; nothing was read or captured"
WITHHELD_NOTE = "the user did not share what is in this window; you only have its name. Do not try to get it another way unless they ask."


def denied(pkt):
    return pkt | {"app_type": "denied", "adapter": None, "confidence": "high", "context": {}, "screenshot": None, "notes": [DENIED_NOTE]}


NOT_SHARED = "GOOP_NOT_SHARED"           # set for the rest of one question after "No" to the sharing card; tools.py refuses to look then


def short_path(path):
    """A path as a card shows it: ~ for the home folder."""
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path == home or path.startswith(home + os.sep) else path


def withheld(pkt):
    return pkt.get("notes") == [WITHHELD_NOTE]


def describe_content(pkt):
    """What sending this packet would share, in plain words, one line each. Empty when there is nothing beyond the window's name."""
    ctx, lines = pkt.get("context") or {}, []
    page, listing, proj = ctx.get("page"), ctx.get("listing") or {}, ctx.get("project") or {}
    if page:
        lines.append(f"The words on the web page ({len(page.get('text') or '')} characters): {page.get('url') or page.get('title') or ''}")
        if page.get("selection"):
            lines.append("The text you have selected")
    if ctx.get("path"):
        lines.append(f"The folder you are looking at: {short_path(ctx['path'])}")
    if proj.get("cwd"):
        lines.append(f"The folder you are in: {short_path(proj['cwd'])}")
    if ctx.get("program"):
        lines.append(f"The program running in the terminal: {ctx['program']}")
    if listing.get("entries"):
        lines.append(f"The names of {len(listing['entries'])} files and folders in it")
    if proj.get("files"):
        lines.append(f"The names of {len(proj['files'])} files and folders in it")
    if proj.get("claude_md"):
        lines.append("The project's notes file (CLAUDE.md)")
    if proj.get("git"):
        lines.append("The project's recent change history")
    if ctx.get("terminal_text"):
        lines.append("The text showing in the terminal")
    if ctx and not lines:                       # never send details without a card just because they have no sentence of their own
        lines.append("Other details about this window")
    return lines


def only_this_window(pkt):
    """Drop what is about other windows or past sessions: other terminals' folders, same-named folders, Claude session records.
    Used when the user is asked before sharing, so the card can name everything that goes."""
    ctx = pkt.get("context") or {}
    for key in ("other_terminals", "alternatives", "resume"):
        ctx.pop(key, None)
    (ctx.get("project") or {}).pop("claude_session", None)
    return pkt


def withhold(pkt):
    """The packet with only the window's name: what is sent when the user says no."""
    window = {k: pkt.get("window", {}).get(k) for k in ("address", "class", "title")}
    return {"version": pkt.get("version"), "ts": pkt.get("ts"), "window": window, "screenshot": None, "app_type": pkt.get("app_type"),
            "adapter": None, "confidence": "low", "context": {}, "notes": [WITHHELD_NOTE]}


def without_file_contents(pkt):
    """Reading files is switched off or asks first: the notes file is a file's contents, so it does not go along by itself."""
    proj = (pkt.get("context") or {}).get("project")
    if proj:
        proj.pop("claude_md", None)
    return pkt


def build(window, snap=None, shots=True):
    pkt = {"version": VERSION, "ts": time.time(), "window": window_summary(window), "screenshot": None}
    if config.is_denied(window):
        return denied(pkt)
    kind = classify.app_type(window.get("class"))
    pkt["app_type"] = kind
    if kind == "terminal":
        ctx, conf = terminal.collect(window, snap or proc.snapshot())
    elif kind == "file_manager":
        ctx, conf = folder.collect(window)
    elif kind == "browser":
        ctx, conf = browser.collect(window)          # the page text from the Goop page reader, when it is installed
        page = ctx.get("page")
        if page and config.is_denied_page(page.get("title"), page.get("url")):
            return denied(pkt)
        if conf == "low" and shots:
            pkt["screenshot"] = screenshot.capture(window)
    else:
        # editors and others: no text adapter yet, so a screenshot is the context
        ctx, conf = {"notes": ["no text adapter for this app yet; screenshot only"]}, "low"
        if shots:
            pkt["screenshot"] = screenshot.capture(window)
    pkt.update(adapter=kind, confidence=conf, notes=ctx.pop("notes", []), context=ctx)
    return pkt
