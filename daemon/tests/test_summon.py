"""W1: "Bring my goop here" and the goop that waits when no window is open."""
import json, os, shutil, subprocess, tempfile, unittest

SHELL = os.path.join(os.path.dirname(__file__), "..", "..", "shell")


def source(name):
    with open(os.path.join(SHELL, name)) as f:
        return f.read()


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Plan(unittest.TestCase):
    def plan(self, perched, geo, active=""):
        js = source("summon.js").replace(".pragma library", "")
        js += f"\nconsole.log(JSON.stringify(plan({json.dumps(perched)}, {json.dumps(geo)}, {json.dumps(active)})))\n"
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.js")
            with open(path, "w") as f:
                f.write(js)
            r = subprocess.run(["node", path], capture_output=True, text=True, timeout=30, check=True)
        p = json.loads(r.stdout)
        return p["do"], p["to"], p["from"]

    HERE, AWAY = {"visible": True}, {"visible": False}

    def test_nothing_on_screen(self):
        self.assertEqual(self.plan([], {}), ("none", "", ""))
        self.assertEqual(self.plan(["a"], {"a": self.AWAY}, "a"), ("none", "", ""))

    def test_first_goop(self):
        self.assertEqual(self.plan([], {"a": self.HERE, "b": self.HERE}, "b"), ("add", "b", ""))

    def test_a_goop_elsewhere_comes_to_the_window_in_use(self):
        self.assertEqual(self.plan(["x"], {"x": self.AWAY, "a": self.HERE}, "a"), ("move", "a", "x"))

    def test_a_goop_already_on_screen_only_wiggles(self):
        self.assertEqual(self.plan(["a"], {"a": self.HERE}, "a"), ("wiggle", "a", ""))
        self.assertEqual(self.plan(["a"], {"a": self.HERE, "b": self.HERE}, "b"), ("wiggle", "a", ""))

    def test_a_stale_focus_falls_back_to_a_visible_window(self):
        self.assertEqual(self.plan([], {"a": self.HERE}, "gone"), ("add", "a", ""))


class Wiring(unittest.TestCase):
    def test_setup_card_needs_no_window(self):
        line = next(l for l in source("Goop.qml").splitlines() if "property bool wantWizard" in l)
        self.assertNotIn("perched", line)
        self.assertIn("stateSeen", line)

    def test_button_ipc_and_waiting_goop(self):
        self.assertIn('"bring"', source("GoopPanel.qml"))
        qml = source("Goop.qml")
        for part in ("function bring(): void", "Summon.plan(", "visible: win.homeGoop"):
            self.assertIn(part, qml)
