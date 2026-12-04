"""W1: what a goop says when a question fails."""
import io, json, os, sys, tempfile, unittest, urllib.error
from unittest import mock

import agent
from goop import errors, readiness
from goop.agent.openai_compat import OpenAICompatProvider

QML = os.path.join(os.path.dirname(__file__), "..", "..", "shell", "Goop.qml")


class Plain(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = os.path.join(tmp.name, "last_error.txt")
        patch = mock.patch.object(errors, "LOG", self.log)
        patch.start()
        self.addCleanup(patch.stop)

    def plain(self, detail, quick=readiness.OK):
        return errors.plain(detail, check=lambda name, provider: quick)

    def test_raw_text_never_reaches_the_bubble_but_is_kept(self):
        raw = 'API Error: 500 {"type":"error","trace":"RAW-DETAIL"}'
        out = self.plain(raw)
        self.assertNotIn("RAW-DETAIL", out["message"])
        self.assertTrue(out["fix"])
        with open(self.log) as f:
            self.assertIn("RAW-DETAIL", f.read())
        self.assertEqual(os.stat(self.log).st_mode & 0o777, 0o600)

    def test_claude_itself_decides_signed_out_or_missing(self):
        self.assertEqual(self.plain("exit code 1", readiness.SIGNED_OUT)["message"], readiness.SIGNED_OUT["message"])
        self.assertEqual(self.plain("the claude CLI was not found on PATH", readiness.MISSING)["message"], readiness.MISSING["message"])

    def server(self, detail, opens=None, **settings):
        """An online or local service failing, through the real quick check with a pretend network."""
        provider = OpenAICompatProvider("local", {"base_url": "http://localhost:11434/v1", "model": "m", **settings})
        def urlopen(req, timeout):
            if opens:
                raise opens
            return io.BytesIO()
        with mock.patch.object(readiness.check_server, "__defaults__", (urlopen,)):
            return errors.plain(detail, provider)

    def test_a_server_that_is_not_running(self):
        out = self.server("cannot reach http://localhost:11434/v1: refused", opens=urllib.error.URLError("refused"))
        self.assertIn("AI program on this computer", out["message"])
        self.assertTrue(out["fix"])

    def test_a_half_set_up_server_names_no_settings(self):
        out = self.server("provider 'local' needs base_url and model in the goop config", model="")
        self.assertEqual(out["message"], readiness.HALF_SET_UP["message"])
        out = self.server("no API key for 'local': set /nowhere", api_key_file="/nonexistent/goop-key")
        self.assertEqual(out["message"], readiness.NO_KEY["message"])

    def test_a_server_that_answers_keeps_the_reason_from_the_error(self):
        out = self.server("model or endpoint not found (HTTP 404)")
        self.assertIn("chosen model", out["message"])

    def test_no_message_asks_for_a_typed_command(self):
        for found in (readiness.SIGNED_OUT, readiness.MISSING, readiness.NO_KEY, readiness.HALF_SET_UP):
            self.assertNotIn("`", found["message"])

    def test_waiting_problems_get_no_fix_button(self):
        for detail in ("429 rate limit", "the model took too long to answer"):
            self.assertFalse(self.plain(detail)["fix"], detail)

    def test_goops_own_notices(self):
        for detail, fix in (("this page is on the privacy deny list", False), ("that window no longer exists", False),
                            ("unknown provider 'x'; available: claude", True)):
            out = self.plain(detail)
            self.assertEqual(out["fix"], fix, detail)
            self.assertNotIn("provider", out["message"])
        self.assertFalse(os.path.exists(self.log))

    def test_a_crash_still_says_something(self):
        out = io.StringIO()
        with mock.patch.object(agent, "main", side_effect=KeyError("boom")), mock.patch.object(sys, "stdout", out):
            agent.run()
        ev = json.loads(out.getvalue())
        self.assertEqual((ev["type"], ev["fix"]), ("error", True))
        self.assertNotIn("boom", ev["message"])


class Bubble(unittest.TestCase):
    def test_errors_stay_and_have_buttons(self):
        with open(QML) as f:
            qml = f.read()
        fail = qml.split("function fail(msg, fix)", 1)[1].split("function closeError", 1)[0]
        self.assertIn("fade.stop()", fail)
        self.assertNotIn("fade.restart", fail)
        self.assertNotIn('"oops', qml)
        for part in ('text: "Fix it"', "win.openSetup(1)", "errorRow.visible ? errorRow", "e.fix"):
            self.assertIn(part, qml)
