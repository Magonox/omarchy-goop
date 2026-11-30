"""W2: connecting an AI. Hermetic: a throwaway config and key folder, and a pretend AI service on this computer."""
import contextlib, io, json, os, stat, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import connect as cli
from goop import config, connect, presets
from goop.agent import openai_compat

SECRET = "sk-test-SECRET123"


class Service(BaseHTTPRequestHandler):
    models = ["tiny"]
    key = None                     # when set, requests must carry it

    def log_message(self, *a):
        pass

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return not self.key or self.headers.get("Authorization") == "Bearer " + self.key

    def do_GET(self):
        self.reply(200, {"data": [{"id": m} for m in self.models]}) if self.allowed() else self.reply(401, {})

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        if not self.allowed():
            return self.reply(401, {"error": {"message": "bad key"}})
        self.reply(200, {"choices": [{"message": {"content": "OK"}}]})


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg = os.path.join(tmp.name, "config.json")
        self.keys = os.path.join(tmp.name, "keys")
        for target, name, value in ((config, "PATH", self.cfg), (connect, "KEY_DIR", self.keys),
                                    (openai_compat, "SESSION_DIR", os.path.join(tmp.name, "sessions"))):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.handler = type("H", (Service,), {})
        server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        self.url = f"http://127.0.0.1:{server.server_port}/v1"
        # online services are "coming soon" for people; their connection code is still tested here
        for name in ("custom", "openai"):
            patch = mock.patch.dict(presets.PRESETS[name], status="experimental")
            patch.start()
            self.addCleanup(patch.stop)

    def saved(self):
        try:
            with open(self.cfg) as f:
                return json.load(f)
        except OSError:
            return {}


class Use(Base):
    def test_a_service_that_answers_is_saved_and_used(self):
        self.handler.key = SECRET
        out = connect.use("custom", key=f"  {SECRET}\n", address=self.url)
        self.assertTrue(out["ok"], out)
        saved = self.saved()
        self.assertEqual(saved["provider"], "custom")
        self.assertEqual(saved["providers"]["custom"]["model"], "tiny")
        path = saved["providers"]["custom"]["api_key_file"]
        self.assertEqual(path, os.path.join(self.keys, "custom"))
        with open(path) as f:
            self.assertEqual(f.read().strip(), SECRET)
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.keys).st_mode), 0o700)
        with open(self.cfg) as f:
            self.assertNotIn(SECRET, f.read())
        self.assertNotIn(SECRET, json.dumps(out))

    def test_a_wrong_key_changes_nothing(self):
        self.handler.key = SECRET
        self.assertTrue(connect.use("custom", key=SECRET, address=self.url)["ok"])
        before = self.saved()
        out = connect.use("custom", key="sk-wrong", address=self.url)
        self.assertFalse(out["ok"])
        self.assertIn("key", out["message"])
        self.assertEqual(self.saved(), before)
        self.assertEqual(os.listdir(self.keys), ["custom"])
        with open(os.path.join(self.keys, "custom")) as f:
            self.assertEqual(f.read().strip(), SECRET)

    def test_with_several_models_one_must_be_chosen(self):
        self.handler.models = ["a", "b"]
        out = connect.use("custom", address=self.url)
        self.assertEqual((out["ok"], out["models"]), (False, ["a", "b"]))
        self.assertEqual(self.saved(), {})
        self.assertTrue(connect.use("custom", model="b", address=self.url)["ok"])

    def test_no_model_downloaded(self):
        self.handler.models = []
        self.assertIn("Download one", connect.use("custom", address=self.url)["message"])

    def test_a_key_is_not_sent_in_the_clear_or_to_a_new_address(self):
        out = connect.use("custom", key=SECRET, address="http://example.com/v1", test=self.fail, urlopen=self.fail)
        self.assertIn("https://", out["message"])
        self.assertTrue(connect.use("custom", key=SECRET, address=self.url)["ok"])
        out = connect.use("custom", address="https://elsewhere.example/v1", test=self.fail, urlopen=self.fail)
        self.assertIn("paste the key again", out["message"])

    def test_a_saved_key_never_goes_to_another_address(self):
        self.assertTrue(connect.use("custom", key=SECRET, address=self.url)["ok"])
        self.assertEqual(connect.saved_key("custom", self.url), SECRET)
        asked = []
        def urlopen(req, timeout):
            asked.append(req.headers)
            return io.BytesIO(b'{"data": []}')
        connect.list_models("custom", address="https://elsewhere.example/v1", urlopen=urlopen)
        self.assertEqual(asked, [{}])
        os.remove(self.cfg)                                     # a left-over key file with no saved choice
        self.assertIsNone(connect.saved_key("custom", "https://elsewhere.example/v1"))

    def test_a_key_in_an_environment_variable_counts(self):
        with open(self.cfg, "w") as f:
            json.dump({"providers": {"openai": {"base_url": self.url, "model": "tiny", "api_key_env": "GOOP_TEST_KEY"}}}, f)
        self.handler.key = SECRET
        with mock.patch.dict(os.environ, {"GOOP_TEST_KEY": SECRET}):
            out = connect.use("openai")
        self.assertTrue(out["ok"], out)
        self.assertNotIn("api_key_file", self.saved()["providers"]["openai"])

    def test_odd_input(self):
        for key in ("", "two words", "x" * 600, "a\nb"):
            self.assertFalse(connect.use("custom", key=key, address=self.url)["ok"], repr(key))
        self.assertFalse(connect.use("custom", address="ftp://x")["ok"])
        self.assertFalse(connect.use("nope")["ok"])
        self.assertIn("needs a key", connect.use("openai", test=self.fail)["message"])
        self.assertEqual(self.saved(), {})

    def test_claude_is_chosen_only_when_it_answers(self):
        with open(self.cfg, "w") as f:
            json.dump({"provider": "custom"}, f)
        self.assertFalse(connect.use_claude(test=lambda m: {"ok": False, "message": "no"})["ok"])
        self.assertEqual(self.saved()["provider"], "custom")
        self.assertTrue(connect.use_claude(test=lambda m: {"ok": True, "message": "yes"})["ok"])
        self.assertEqual(self.saved()["provider"], "claude")


class Looking(Base):
    def test_choices_say_which_local_programs_run(self):
        with mock.patch.dict(presets.PRESETS["ollama"], base_url=self.url), \
                mock.patch.dict(presets.PRESETS["lmstudio"], base_url="http://127.0.0.1:9/v1"):
            found = {c["id"]: c for c in connect.choices()}
        self.assertEqual((found["ollama"]["running"], found["ollama"]["models"]), (True, ["tiny"]))
        self.assertFalse(found["lmstudio"]["running"])
        self.assertTrue(found["claude"]["active"])
        self.assertEqual([n for n, c in found.items() if c["status"] == "ready"], ["claude"])
        self.assertEqual(sorted(n for n, c in found.items() if c["status"] == "experimental" and c["kind"] == "local"), ["lmstudio", "ollama"])
        self.assertIn("18+", found["claude"]["age"])

    def test_the_key_arrives_on_stdin_and_never_comes_back(self):
        self.handler.key = SECRET
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["use", "custom", "--address", self.url, "--stdin"], stdin=io.StringIO(json.dumps({"key": SECRET}) + "\n"))
        self.assertTrue(json.loads(out.getvalue())["ok"], out.getvalue())
        self.assertNotIn(SECRET, out.getvalue())
        self.assertNotIn("--key", open(cli.__file__).read())
