"""W3: page 5, "Try it", and one heading and two text sizes on every page."""
import io, json, os, re, subprocess, unittest
from unittest import mock

from goop import config, readiness, tryit
from goop.agent import openai_compat

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


def card():
    with open(os.path.join(ROOT, "shell", "Wizard.qml")) as f:
        return f.read()


def cfg(**more):
    return mock.patch.object(config, "load", return_value={**config.DEFAULTS, **more})


class Ask(unittest.TestCase):
    def test_claude_gets_no_tools_and_nothing_from_a_window(self):
        seen = []
        def run(cmd, **k):
            seen.append((cmd, k))
            return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "I can explain windows."}), "")
        with cfg(young_user=True), mock.patch.object(tryit.private, "makedirs"):
            out = tryit.ask(run=run)
        self.assertEqual((out["ok"], out["message"]), (True, "I can explain windows."))
        cmd, k = seen[0]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertEqual(k["input"], tryit.QUESTION)
        self.assertIn("YOUNG USER", cmd[cmd.index("--system-prompt") + 1])

    def test_another_ai_is_asked_without_tools(self):
        bodies = []
        def urlopen(req, timeout):
            bodies.append(json.loads(req.data))
            return io.BytesIO(json.dumps({"choices": [{"message": {"content": "Hello"}}]}).encode())
        entry = {"base_url": "http://localhost:11434/v1", "model": "m"}
        with cfg(provider="ollama", providers={"ollama": entry}), mock.patch.object(openai_compat.urllib.request, "urlopen", urlopen), \
                mock.patch.object(openai_compat, "save_session", return_value="s"):
            self.assertEqual(tryit.ask()["message"], "Hello")
        self.assertNotIn("tools", bodies[0])
        self.assertNotIn("tool_choice", bodies[0])

    def test_a_failure_is_worded_for_the_person_setting_up(self):
        def run(cmd, **k):
            return subprocess.CompletedProcess(cmd, 1, json.dumps({"is_error": True, "result": "401 please log in"}), "")
        with cfg(), mock.patch.object(tryit.private, "makedirs"):
            out = tryit.ask(run=run)
        self.assertFalse(out["ok"])
        self.assertNotIn("grown-up", out["message"])


class Page(unittest.TestCase):
    def setUp(self):
        self.qml = card()
        self.pages = self.qml.split("// ---------- 1:", 1)[1].split("// footer: dots", 1)[0]
        self.five = self.qml.split("// ---------- 5: try it", 1)[1].split("// footer: dots", 1)[0]

    def test_three_things_to_try(self):
        for words in ("Ask something", "What can you do?", "Practise saying no", "nothing will happen", "No, don't", "Yes, do it",
                      "Watch a 3D lesson", "Show me a jet engine", "Bring my goop here", "Uses a little of your plan"):
            self.assertIn(words, self.five)
        self.assertIn('app.provider === "claude" && ok("quick3d")', self.qml)

    def test_the_practice_card_does_nothing(self):
        practice = self.five.split("2. Practise saying no", 1)[1].split("3. Watch", 1)[0]
        for acting in ("execDetached", "Process", ".running = true", "answer.py"):
            self.assertNotIn(acting, practice)
        self.assertIn("enabled: wz.practiceArmed", practice)
        self.assertIn('visible: wz.practice !== "shown"', self.five)          # or the page runs into Back and Finish

    def test_one_heading_and_two_sizes(self):
        for heading in ('"Hi! I\'m Goop."', '"Give Goop a voice"', '"You\'re in charge"', '"Let\'s try Goop!"', '"Optional extras"'):
            self.assertNotIn(heading, self.pages)
        self.assertIn("of 3", self.qml)
        self.assertEqual(set(re.findall(r"font\.pixelSize: (\d+)", self.pages)) - {"26"}, set())      # 26: the pictures on page 1
