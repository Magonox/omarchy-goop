"""Running an extra's install script for the setup card: plain steps while it works, one plain sentence at the end.

The scripts print what a terminal user wants to see. The card shows none of it; the whole output is kept in
~/.cache/goop/install-<what>.log (owner-only) for the grown-up."""
import os, subprocess

from . import private

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.expanduser("~/.cache/goop")

# what -> (script, [(text in the script's output, what the card says from then on)], what it says when done)
EXTRAS = {
    "voice": (os.path.join(ROOT, "setup.sh"),
              [("Voice: Piper venv", "Step 1 of 3: getting the voice program. This can take a few minutes."),
               ("Voice model:", "Step 2 of 3: getting Goop's voice."),
               ("Voice input: Moonshine", "Step 3 of 3: getting the listening part.")],
              "Done. Goop can talk and listen now."),
    "pagereader": (os.path.join(ROOT, "bin", "goop-install-pagereader"), [],
                   "Done. Close the web browser and open it again."),
}
NO_LISTENING = "could not download the speech model"        # setup.sh only warns about this and carries on

# (words in the output, plain sentence). The first match wins: pip also says "no matching version" when it is offline.
PROBLEMS = [
    (("no space left", "disk quota exceeded"),
     "There is not enough free space on this computer. Ask a grown-up to make room, then press Try again."),
    (("name resolution", "could not resolve", "name or service not known", "new connection", "newconnectionerror",
      "network is unreachable", "connection refused", "connection reset", "timed out", "urlopen error", "connectionerror",
      "max retries"),
     "I could not download it. Check the internet, then press Try again."),
    (("permission denied", "read-only file system"),
     "The computer did not let me save the files. Ask a grown-up for help."),
    (("no matching distribution", "could not find a version"),
     "This computer cannot run the voice yet. Ask a grown-up for help."),
]
UNKNOWN = "It did not finish. Press Try again. If it still does not work, ask a grown-up."


def log_path(what):
    return os.path.join(LOG_DIR, f"install-{what}.log")


def explain(output):
    low = output.lower()
    return next((sentence for words, sentence in PROBLEMS if any(w in low for w in words)), UNKNOWN)


def run(what, say, popen=subprocess.Popen):
    """Install `what`, calling say(event) with {"type": "progress", "message"} and one {"type": "done", "ok", "message"}."""
    script, steps, finished = EXTRAS[what]
    say({"type": "progress", "message": "Starting..."})
    private.makedirs(LOG_DIR)
    output = []
    try:
        with private.open_file(log_path(what)) as log:
            proc = popen(["bash", script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors="replace")
            for line in proc.stdout:
                log.write(line)
                log.flush()
                output.append(line)
                for marker, message in steps:
                    if marker in line:
                        say({"type": "progress", "message": message})
            code = proc.wait()
    except OSError as e:
        code, output = 1, [str(e)]
    text = "".join(output)
    where = f" (Details for a grown-up: {log_path(what).replace(os.path.expanduser('~'), '~', 1)})"
    if code != 0:
        say({"type": "done", "ok": False, "message": explain(text) + where})
    elif NO_LISTENING in text:
        say({"type": "done", "ok": False,
             "message": "Goop can talk, but the listening part did not download. Check the internet, then press Try again." + where})
    else:
        say({"type": "done", "ok": True, "message": finished})
