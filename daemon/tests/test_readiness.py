"""W1: is the AI really ready? No real model, network or account is used."""
import io, json, subprocess, unittest, urllib.error
from unittest import mock

from goop import readiness

SECRET = "someone@example.com"


def runner(stdout="", code=0, error=None):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        if error:
            raise error
        return subprocess.CompletedProcess(cmd, code, stdout, "")
    run.calls = calls
    return run


def status(logged_in):
    return json.dumps({"loggedIn": logged_in, "email": SECRET, "orgName": "Org"})


class Claude(unittest.TestCase):
    HERE = staticmethod(lambda t: "/bin/" + t)

    def test_states(self):
        self.assertEqual(readiness.check_claude(which=lambda t: None)["state"], "missing")
        self.assertEqual(readiness.check_claude(self.HERE, runner(status(True)))["state"], "ok")
        self.assertEqual(readiness.check_claude(self.HERE, runner(status(False), code=1))["state"], "signed_out")
        for broken in (runner("usage: ..."), runner("{}"), runner("[1]"), runner(error=subprocess.TimeoutExpired("c", 1)), runner(error=OSError())):
            self.assertEqual(readiness.check_claude(self.HERE, broken)["state"], "unknown")

    def test_account_details_are_never_passed_on(self):
        for logged_in in (True, False):
            self.assertNotIn(SECRET, json.dumps(readiness.check_claude(self.HERE, runner(status(logged_in)))))

    def ask(self, auth, reply):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, auth if cmd[1] == "auth" else reply, "")
        with mock.patch.object(readiness.shutil, "which", return_value="/bin/claude"), mock.patch.object(readiness.private, "makedirs"), \
                mock.patch.object(readiness, "check_claude", wraps=lambda **kw: readiness.result("ok" if json.loads(auth)["loggedIn"] else "signed_out", "m")):
            return readiness.test_claude("haiku", run=run), calls

    def test_the_question_is_asked_without_tools_or_user_settings(self):
        out, calls = self.ask(status(True), json.dumps({"result": "OK", "is_error": False}))
        self.assertTrue(out["ok"])
        cmd, = calls
        for flag in ("--tools", "--strict-mcp-config", "--setting-sources", "--no-session-persistence"):
            self.assertIn(flag, cmd)

    def test_signed_out_asks_nothing(self):
        out, calls = self.ask(status(False), "")
        self.assertEqual((out["state"], calls), ("signed_out", []))

    def test_errors_become_plain_sentences(self):
        out, _ = self.ask(status(True), json.dumps({"is_error": True, "result": "API Error: 429 rate limit {json}"}))
        self.assertEqual(out["state"], "limit")
        self.assertNotIn("429", out["message"])


class Explain(unittest.TestCase):
    def test_kinds(self):
        for text, state in (("Please run /login", "signed_out"), ("the API key was rejected (HTTP 401)", "signed_out"),
                            ("rate limited or out of quota (HTTP 429)", "limit"), ("the model took too long to answer", "slow"),
                            ("cannot reach http://localhost:1234: refused", "unreachable"), ("model or endpoint not found (HTTP 404)", "bad_model"),
                            ("Traceback (most recent call last)", "error"), (None, "error")):
            self.assertEqual(readiness.explain(text)["state"], state, text)


class Server(unittest.TestCase):
    class P:
        base_url, timeout = "http://localhost:1234/v1", 120

        def __init__(self, problem=None, key=None, events=()):
            self._problem, self._key, self._events = problem, key, events

        def problem(self):
            return self._problem

        def api_key(self):
            return self._key

        def run(self, req):
            return iter(self._events)

    def opens(self, error=None):
        def urlopen(req, timeout):
            if error:
                raise error
            return io.BytesIO(b"{}")
        return urlopen

    def test_states(self):
        http = lambda code: urllib.error.HTTPError("u", code, "x", {}, None)
        check = lambda p, e=None: readiness.check_server(p, self.opens(e))["state"]
        self.assertEqual(check(self.P(problem="needs base_url")), "not_configured")
        self.assertEqual(check(self.P()), "ok")
        self.assertEqual(check(self.P(key="k"), http(401)), "bad_key")
        self.assertEqual(check(self.P(), http(404)), "ok")
        self.assertEqual(check(self.P(), http(500)), "unreachable")
        self.assertEqual(check(self.P(), urllib.error.URLError("refused")), "unreachable")

    def test_the_question(self):
        with mock.patch.object(readiness, "check_server", return_value=readiness.OK):
            self.assertTrue(readiness.test_server(self.P(events=[{"type": "done", "text": "OK"}]))["ok"])
            self.assertEqual(readiness.test_server(self.P(events=[{"type": "error", "message": "HTTP 429"}]))["state"], "limit")
            self.assertFalse(readiness.test_server(self.P())["ok"])
