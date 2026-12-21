"""W3: page 2, "Choose the AI": which steps are done, what each button runs, and the model download."""
import io, json, os, re, unittest
from unittest import mock

import connect as cli
from goop import config, connect, readiness

QML = os.path.join(os.path.dirname(__file__), "..", "..", "shell", "Wizard.qml")


def have(*programs):
    return lambda name: "/usr/bin/" + name if name in programs else None


def listing(*models):
    return lambda req, timeout: io.BytesIO(json.dumps({"data": [{"id": m} for m in models]}).encode())


def down(req, timeout):
    raise OSError("refused")


class Base(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(config, "load", return_value=dict(config.DEFAULTS))
        patch.start()
        self.addCleanup(patch.stop)


class Steps(Base):
    def done(self, choice, **k):
        out = connect.status(choice, **k)
        return [(s["id"], s["done"]) for s in out["steps"]]

    def test_claude(self):
        signed_out = lambda: readiness.SIGNED_OUT
        self.assertEqual(self.done("claude", which=have(), check_claude=self.fail), [("install", False), ("signin", False), ("test", False)])
        self.assertEqual(self.done("claude", which=have("claude"), check_claude=signed_out)[:2], [("install", True), ("signin", False)])
        self.assertEqual(self.done("claude", which=have("claude"), check_claude=lambda: readiness.OK), [("install", True), ("signin", True), ("test", False)])

    def test_already_connected(self):
        ready = lambda: readiness.OK
        self.assertTrue(connect.status("claude", which=have("claude"), check_claude=ready)["connected"])
        self.assertFalse(connect.status("claude", which=have("claude"), check_claude=lambda: readiness.SIGNED_OUT)["connected"])
        # ready, but not the AI in use
        self.assertFalse(connect.status("ollama", which=have("ollama"), urlopen=listing(connect.LOCAL_MODEL))["connected"])
        with mock.patch.object(config, "load", return_value={**config.DEFAULTS, "provider": "ollama"}):
            self.assertTrue(connect.status("ollama", which=have("ollama"), urlopen=listing())["connected"])
            self.assertFalse(connect.status("ollama", which=have("ollama"), urlopen=down)["connected"])

    def test_local(self):
        self.assertEqual([d for _, d in self.done("ollama", which=have(), urlopen=self.fail)], [False] * 4)
        self.assertEqual([d for _, d in self.done("ollama", which=have("ollama"), urlopen=down)], [True, False, False, False])
        self.assertEqual([d for _, d in self.done("ollama", which=have("ollama"), urlopen=listing())], [True, True, False, False])
        self.assertEqual([d for _, d in self.done("ollama", which=have("ollama"), urlopen=listing(connect.LOCAL_MODEL))], [True, True, True, False])
        self.assertFalse(connect.status("openai")["ok"])


class Buttons(Base):
    def test_fixed_commands_in_a_terminal(self):
        run = []
        for choice, step, command in (("claude", "install", "omarchy-pkg-add claude-code"), ("claude", "signin", "claude auth login --claudeai"),
                                      ("ollama", "install", "omarchy-pkg-add ollama"), ("ollama", "start", "sudo systemctl enable --now ollama")):
            out = connect.open_terminal(choice, step, which=have(connect.LAUNCHER), popen=lambda args, **k: run.append((args, k)))
            self.assertTrue(out["ok"])
            self.assertEqual(run[-1][0], [connect.LAUNCHER, command])
            self.assertTrue(run[-1][1]["start_new_session"])

    def test_nothing_else_can_be_run(self):
        for choice, step in (("ollama", "download"), ("ollama", "test"), ("claude", "install; rm -rf ~"), ("x", "install")):
            self.assertFalse(connect.open_terminal(choice, step, which=have(connect.LAUNCHER), popen=self.fail)["ok"])

    def test_the_right_ollama_for_the_graphics_card(self):
        self.assertEqual(connect.ollama_package(have("nvidia-smi")), "ollama-cuda")
        self.assertEqual(connect.ollama_package(have("rocminfo")), "ollama-rocm")
        self.assertEqual(connect.ollama_package(have()), "ollama")


class Download(Base):
    def run_with(self, lines, free=10**12):
        said, asked = [], []
        def urlopen(req, timeout):
            asked.append(json.loads(req.data))
            return io.BytesIO("".join(json.dumps(x) + "\n" for x in lines).encode())
        connect.download(said.append, urlopen=urlopen, free=free)
        return said, asked

    def test_progress_then_done(self):
        said, asked = self.run_with([{"status": "pulling manifest"}, {"total": 1000, "completed": 900},
                                     {"total": 2_000_000_000, "completed": 500_000_000}, {"total": 2_000_000_000, "completed": 500_000_001},
                                     {"status": "success"}])
        self.assertEqual(asked, [{"model": connect.LOCAL_MODEL, "stream": True}])
        self.assertEqual([e["message"] for e in said[1:-1]], ["Downloading: 25% of 2.0 GB"])
        self.assertEqual((said[-1]["type"], said[-1]["ok"]), ("done", True))

    def test_failures_in_plain_words(self):
        for lines in ([{"error": "dial tcp: lookup registry: no such host"}], [{"status": "pulling manifest"}]):
            end = self.run_with(lines)[0][-1]
            self.assertFalse(end["ok"])
            self.assertIn("Check the internet", end["message"])
            self.assertNotIn("dial tcp", end["message"])
        said, asked = self.run_with([], free=10**9)
        self.assertEqual(asked, [])
        self.assertIn("free space", said[-1]["message"])


class Card(unittest.TestCase):
    def setUp(self):
        with open(QML) as f:
            self.qml = f.read()

    def test_the_page(self):
        for words in ("Choose the AI", "Step ", "For adults (18+). Accounts can't be shared.",
                      "Experimental", "Coming soon", "needs the password", "Finish later", "Optional extras", "Try again"):
            self.assertIn(words, self.qml)
        for gone in ("Time to get a grown-up", "I'm the grown-up", "Ask a grown-up"):
            self.assertNotIn(gone, self.qml)

    def test_page_one(self):
        page = self.qml.split("// ---------- 1: meet goop", 1)[1].split("// ---------- 2:", 1)[0]
        for words in ("Click me", "I ask first", "I'm an AI,", "I can be wrong"):
            self.assertIn(words, page)
        self.assertIn("Hi! I'm Goop.", self.qml)
        self.assertIn("Let\'s set me up", self.qml)

    def test_setup_can_be_skipped_from_any_page(self):
        header = self.qml.split("// header:", 1)[1].split("// ---------- 1:", 1)[0]
        self.assertIn('text: "Skip setup"', header)
        self.assertNotIn("visible: wz.step", header)
        self.assertEqual(self.qml.count('text: "Skip setup"'), 1)
        self.assertNotIn("setup_version", self.qml.split("function finishLater()", 1)[1].split("\n", 1)[0])

    def test_one_button_moves_on_and_it_is_always_in_the_same_place(self):
        footer = self.qml.split("// footer: dots", 1)[1]
        self.assertEqual(footer.count("onClicked: wz.goNext()"), 1)
        self.assertNotIn("visible: wz.step !== 1", footer)
        pages = self.qml.split("// ---------- 1:", 1)[1].split("// footer: dots", 1)[0]
        for moving_on in ('text: "Next"', 'text: "Done"', 'text: "Finish"', "Skip, I'll type instead", "wz.step +=", "goNext"):
            self.assertNotIn(moving_on, pages)
        self.assertIsNone(re.search(r"wz\.step\s*=(?!=)", pages))                  # no page changes the page itself
        self.assertIn('aiStage === "connect" ? aiCanGo', self.qml)             # no going on past a test that failed
        self.assertIn("aiResult ? aiResult.ok : aiConnected", self.qml)

    def test_the_card_gets_out_of_the_way_of_the_password_window(self):
        for part in ('implicitHeight: aiWaiting !== "" ? 96 : 566', 'anchors.bottom: aiWaiting !== ""', "Back to setup", "Goop never sees it"):
            self.assertIn(part, self.qml)

    def test_each_page_number_is_used_once(self):
        for n in range(5):
            self.assertEqual(self.qml.count(f"visible: wz.step === {n}\n"), 1, n)


class Cli(Base):
    def test_download_prints_one_line_per_event(self):
        with mock.patch.object(connect, "download", lambda say: say({"type": "done", "ok": True, "message": "x"})), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            cli.main(["download"])
        self.assertEqual(json.loads(out.getvalue())["type"], "done")
