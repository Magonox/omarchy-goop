"""W3: the voice page, and setup messages worded for the parent."""
import os, re, unittest
from unittest import mock

from goop import config, connect, installer, readiness

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


class Words(unittest.TestCase):
    def test_every_everyday_message_has_a_setup_version(self):
        said = re.findall(r'"((?:[^"\n]*)grown-up(?:[^"\n]*))"', read("daemon", "goop", "readiness.py").split("SETUP_WORDS = {")[0]
                          + read("daemon", "goop", "readiness.py").split("# ---- the quick check ----")[1])
        self.assertGreaterEqual(len(said), 9)
        for message in said:
            worded = readiness.for_setup({"ok": False, "state": "x", "message": message})["message"]
            self.assertNotIn("grown-up", worded, message)

    def test_setup_screens_speak_to_the_parent(self):
        with mock.patch.object(config, "load", return_value=dict(config.DEFAULTS)):
            out = connect.use_claude(test=lambda m: readiness.SIGNED_OUT)
        self.assertEqual((out["state"], "grown-up" in out["message"]), ("signed_out", False))
        self.assertNotIn("grown-up", installer.UNKNOWN + "".join(s for _, s in installer.PROBLEMS))
        self.assertIn("grown-up", readiness.SIGNED_OUT["message"])           # everyday use is unchanged


class HowCareful(unittest.TestCase):
    def test_the_page(self):
        page = read("shell", "Wizard.qml").split("// ---------- 4: how careful", 1)[1].split("// ---------- 5:", 1)[0]
        for words in ("You're in charge", "How careful should Goop be?", "Goop asks before it changes anything.", "Goop also asks before it looks.",
                      "A child will use Goop", "it isn't a filter or a lock", "Each uses your Claude plan", "3D lessons need Claude",
                      "builds one without asking"):                              # the switch never hides that "auto" is on
            self.assertIn(words, page)


class Voice(unittest.TestCase):
    def test_the_page(self):
        page = read("shell", "Wizard.qml").split("// ---------- 3: voice", 1)[1].split("// ---------- 4:", 1)[0]
        for words in ("Give Goop a voice", "Your voice stays on your computer", "Get the voice", "Hear Goop", "Try your microphone",
                      "I heard:", "Skip, I'll type instead"):
            self.assertIn(words, page)
        self.assertNotIn("Switch {", page)

    def test_what_the_test_hears_is_never_sent(self):
        qml = read("shell", "Goop.qml")
        heard = qml.split('else if (e.type === "final" && micTesting) {', 1)[1].split('else if (e.type === "final")', 1)[0]
        self.assertNotIn("sttFinal", heard)
        self.assertNotIn("ask(", heard)
        self.assertIn('if (micTesting) micHeard = e.text; else sttPartial(e.text)', qml)

    def test_leaving_closes_the_microphone(self):
        card = read("shell", "Wizard.qml")
        self.assertIn("onStepChanged: app.stopMicTest()", card)
        self.assertIn("if (!visible) app.stopMicTest()", card)
        self.assertIn("cancelListening();", read("shell", "Goop.qml").split("function stopMicTest()", 1)[1].split("\n    }", 1)[0])
