#!/usr/bin/env python3
"""Ask the agent about a window. Streams goop events as JSON lines on stdout.

  agent.py --address 0x... --stdin [--session ID] [--provider claude]      (the shell: the question arrives as one JSON line)
  agent.py --address 0x... --command "what is this?" [--session ID]        (by hand in a terminal)

The shell must use --stdin: command-line arguments are readable by every local account (/proc/<pid>/cmdline), and the
question can be private. The stdin line is {"command": "..."}.

Context is built fresh from the window at ask time. A window on the privacy deny list is never sent anywhere.
"""
import argparse, json, os, signal, sys, threading, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from goop import access, approvals, config, errors, halt, hypr, packet, private, risk  # noqa: E402
from goop.agent import events, prompt, registry  # noqa: E402
from goop.agent.base import AgentRequest  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.expanduser("~/.cache/goop/run")
LAST = os.path.expanduser("~/.cache/goop/last_response.md")


_output = threading.Lock()
_over = threading.Event()                    # the time limit has spoken: nothing more may be said


def emit(ev, last=False):
    with _output:
        if _over.is_set():
            return
        if last:
            _over.set()
        print(json.dumps(ev), flush=True)


def too_slow(address, provider):
    emit(errors.plain("the model took too long to answer", provider), last=True)
    halt.cancel(address)
    os._exit(0)                              # the main thread may be stuck waiting on the model


def stop(address):
    """The Stop button, or the shell closing: end everything this question started."""
    halt.cancel(address)
    os._exit(0)


def read_command(args, stdin):
    """The user's question, from --command or from one JSON line on stdin. Raises ValueError with a readable message."""
    if args.command is not None:
        return args.command
    line = stdin.readline()
    try:
        command = json.loads(line)["command"]
    except (ValueError, KeyError, TypeError):
        raise ValueError("the question did not arrive on stdin") from None
    if not isinstance(command, str) or not command.strip():
        raise ValueError("the question was empty")
    return command


def native_reads_allowed(project_cwd, cfg):
    """Claude's own Read/Glob/Grep skip goop's approval cards, so they are offered only in a project folder and only when the access
    setting lets files in the window's folder be read at once ("Look only" and "Ask first" do; "Ask for everything" and read_files off/ask do not)."""
    return bool(project_cwd) and access.policy(cfg)["read"] == "folder"


def share(pkt, address, cfg, ask=approvals.request):
    """What of the window goes to the model with the question, by the access setting. "Ask for everything" shows one card first."""
    policy = access.policy(cfg)
    if policy["read"] != "folder":
        pkt = packet.without_file_contents(pkt)
    if policy["context"] == "ask":
        pkt = packet.only_this_window(pkt)
    lines = packet.describe_content(pkt)
    if policy["context"] != "ask" or not lines:
        return pkt
    yes = ask(address, "context", "If you say no, only your question and the window's name are sent.", "\n".join(lines),
              explain=risk.meaning("context"))
    return pkt if yes else packet.withhold(pkt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--command", help="the question (visible to other local users in the process list; prefer --stdin)")
    src.add_argument("--stdin", action="store_true", help='read the question as one JSON line: {"command": "..."}')
    ap.add_argument("--session")
    ap.add_argument("--provider")
    a = ap.parse_args()

    if a.stdin:                              # the shell's Stop button sends SIGTERM
        signal.signal(signal.SIGTERM, lambda *_: stop(a.address))
    if not config.is_enabled():
        return emit(errors.plain("goop is turned off"))
    try:
        command = read_command(a, sys.stdin)
    except ValueError as e:
        return emit(errors.plain(str(e)))

    clients, _ = hypr.snapshot()
    window = next((c for c in clients if c["address"] == a.address and c["mapped"]), None)
    if not window:
        return emit(errors.plain("that window no longer exists"))
    if config.is_denied(window):
        return emit(errors.plain("this window is on the privacy deny list"))

    cfg = config.load()
    try:
        provider = registry.get(a.provider)
    except ValueError as e:
        return emit(errors.plain(str(e)))

    limit = halt.Limit(a.address, halt.seconds(cfg, getattr(provider, "local", False)), lambda: too_slow(a.address, provider))
    try:
        answer(a, cfg, provider, window, command)
    finally:
        limit.close()


def answer(a, cfg, provider, window, command):
    """From a checked window to the model's reply."""
    pkt = packet.build(window, shots=False)
    if pkt["app_type"] == "denied":          # the page's own address or title is on the list, though the window's title was not
        return emit(errors.plain("this page is on the privacy deny list"))
    proj = (pkt.get("context") or {}).get("project") or {}
    # Claude reads a project's notes by itself when it runs inside the folder, so it only runs there when files may be read at once
    project_cwd = proj.get("cwd") if proj.get("is_project") and access.policy(cfg)["read"] == "folder" else None
    emit(events.start(provider.name, pkt["app_type"]))
    pkt = share(pkt, a.address, cfg)
    refused = {packet.NOT_SHARED: "1"} if packet.withheld(pkt) else {}     # "No" holds for the whole question, tools included
    os.environ.pop(packet.NOT_SHARED, None)
    os.environ.update(refused)                                             # tools that run in this process (OpenAI-compatible providers)
    native_reads = native_reads_allowed(project_cwd, cfg)
    private.makedirs(RUN_DIR)

    mcp = os.path.join(RUN_DIR, f"mcp-{a.address}.json")
    with private.open_file(mcp) as f:
        json.dump({"mcpServers": {"goop": {"command": sys.executable, "args": [os.path.join(HERE, "mcp_server.py")],
                                           "env": {"GOOP_WINDOW": a.address, **refused}}}}, f)

    req = AgentRequest(
        command=command, packet=pkt, window_address=a.address,
        system=prompt.system_for(access.level(cfg), lessons=access.explainers(cfg) != "never", young=cfg.get("young_user") is True,
                                 claude=provider.name == "claude", local=getattr(provider, "local", False)), prompt=prompt.user_prompt(pkt, command),
        session=a.session, cwd=project_cwd or RUN_DIR, mcp_config=mcp,
        model=cfg.get("model"), read_paths=native_reads,
    )
    for ev in provider.run(req):
        if ev["type"] == "error":
            ev = errors.plain(ev.get("message"), provider)
        emit(ev)
        if ev["type"] == "done":
            private.makedirs(os.path.dirname(LAST))
            with private.open_file(LAST) as f:
                f.write(ev["text"] + "\n")


def run():
    """main(), but a bug or a surprise still ends in a plain sentence instead of a silent exit."""
    try:
        main()
    except Exception:
        errors.remember(traceback.format_exc())
        emit({"type": "error", "message": "Something went wrong. Try asking again.", "fix": True})


if __name__ == "__main__":
    run()
