"""What a goop says when a question fails: a plain sentence, and whether a "Fix it" button (opens the setup card) would help.
The raw text goes to ~/.cache/goop/last_error.txt (owner-only) for the grown-up who wants it; it is never shown in the bubble."""
import os, time

from . import private, readiness

LOG = os.path.expanduser("~/.cache/goop/last_error.txt")

# Goop's own refusals and notices: (text to recognise, what the goop says, fix button)
OWN = [
    ("privacy deny list", "That is private, so I did not look at it.", False),
    ("that window no longer exists", "That window was closed. Try a goop on another window.", False),
    ("goop is turned off", "Goop is switched off. Click the ghost at the top of the screen to turn it on.", False),
    ("did not arrive on stdin", "I did not get your question. Please ask again.", False),
    ("question was empty", "I did not get your question. Please ask again.", False),
    ("sent an empty answer", "I did not get an answer. Try asking again, maybe in other words.", False),
    ("unknown provider", "The AI chosen in the settings is not set up.", True),
    ("has an unknown type", "The AI chosen in the settings is not set up.", True),
]
NO_FIX = {"limit", "slow"}                                   # nothing in the setup card helps; waiting does
# what the quick check is certain about, so it beats a guess made from the error text
CERTAIN = {"missing", "signed_out", "not_configured", "bad_key", "unreachable"}


def remember(detail):
    try:
        private.makedirs(os.path.dirname(LOG))
        with private.open_file(LOG) as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\n{detail}\n")
    except OSError:
        pass                                                 # not being able to note it must not hide the message


def plain(detail, provider=None, check=readiness.check):
    """The error event for the shell: {"type": "error", "message": plain sentence, "fix": bool}.
    `provider` is the one that failed (None: Claude); its free quick check is asked what is wrong."""
    low = (detail or "").lower()
    for known, message, fix in OWN:
        if known in low:
            return {"type": "error", "message": message, "fix": fix}
    remember(detail)
    found = readiness.explain(detail)
    if found["state"] not in NO_FIX:
        quick = check(getattr(provider, "name", "claude"), provider)
        if quick["state"] in CERTAIN:
            found = quick
    return {"type": "error", "message": found["message"], "fix": found["state"] not in NO_FIX}
