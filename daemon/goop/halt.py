"""Ending a question early: the Stop button (the shell sends the agent SIGTERM) and the time limit.

Both must leave nothing that can still act: a card that is waiting is answered "no" first, then every process the question
started is ended. A 3D lesson that was already accepted is built by its own process and is left alone."""
import os, signal, threading, time

from . import approvals

LIMIT = 180                                # seconds of the AI working; time a card waits for the person does not count
LOCAL_LIMIT = 360                          # a model on this computer is much slower
KEEP = ("explain_run.py", "goop-explain")  # the lesson builder and player outlive the question that asked for them


def _read(pid, name):
    with open(f"/proc/{pid}/{name}", "rb") as f:
        return f.read().decode(errors="replace")


def descendants(root=None):
    """Process ids started by `root` (default: this process), however deep, without the lesson processes."""
    children = {}
    for n in os.listdir("/proc"):
        if not n.isdigit():
            continue
        try:
            parent = int(_read(n, "stat").rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        children.setdefault(parent, []).append(int(n))
    found, todo = [], list(children.get(root or os.getpid(), []))
    while todo:
        pid = todo.pop()
        try:
            if any(k in _read(pid, "cmdline") for k in KEEP):
                continue
        except OSError:
            continue
        found.append(pid)
        todo += children.get(pid, [])
    return found


def _alive(pid):
    try:
        return _read(pid, "stat").rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return False


def end(pids, wait=1.0):
    """Ask them to stop; whatever is still running after `wait` seconds is killed."""
    def send(sig, which):
        for pid in which:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
    send(signal.SIGTERM, pids)
    deadline = time.time() + wait
    while time.time() < deadline and any(_alive(p) for p in pids):
        time.sleep(0.05)
    send(signal.SIGKILL, [p for p in pids if _alive(p)])


def waiting_cards(address):
    return [a for a in approvals.pending() if a["address"] == address]


def cancel(address):
    """Answer this window's waiting cards "no", end everything the question started, and take the cards away."""
    cards = waiting_cards(address)
    for a in cards:
        approvals.answer(a["id"], False)
    end(descendants())
    for a in cards:
        for suffix in (".json", ".answer"):
            try:
                os.remove(os.path.join(approvals.DIR, a["id"] + suffix))
            except OSError:
                pass


class Limit:
    """Calls `on_expire` once the AI has worked for `seconds`. A background thread; `close()` when the question is over."""

    def __init__(self, address, seconds, on_expire, tick=0.5):
        self.address, self.left, self.on_expire, self.tick = address, seconds, on_expire, tick
        self.closed = threading.Event()
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()

    def _watch(self):
        last = time.monotonic()
        while not self.closed.wait(self.tick):
            now = time.monotonic()
            if not waiting_cards(self.address):
                self.left -= now - last
            last = now
            if self.left <= 0:
                self.on_expire()
                return

    def close(self):
        self.closed.set()


def seconds(cfg, local=False):
    """The limit from the config (`question_timeout`, seconds), for a slow model on this computer; anything odd means the default."""
    value = cfg.get("question_timeout")
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 else (LOCAL_LIMIT if local else LIMIT)
