"""W2: an AI on this computer is experimental: safe defaults, no 3D lessons, and the person is told."""
import io, json, os, unittest
from unittest import mock

from goop import access, config, connect, errors, halt, presets, tools
from goop.agent import openai_compat, prompt
from goop.agent.base import AgentRequest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
LOCAL = {"base_url": "http://localhost:11434/v1", "model": "m"}


def provider(**settings):
    return openai_compat.OpenAICompatProvider("x", {**LOCAL, **settings})


def reply(content="", finish="stop"):
    return {"choices": [{"message": {"content": content}, "finish_reason": finish}]}


class Defaults(unittest.TestCase):
    def sent(self, p):
        bodies = []
        def urlopen(req, timeout):
            bodies.append(json.loads(req.data))
            return io.BytesIO(json.dumps(reply("hi")).encode())
        with mock.patch.object(openai_compat.urllib.request, "urlopen", urlopen):
            p._post([])
        return bodies[0]

    def test_a_local_model_is_asked_not_to_think_and_to_be_brief(self):
        body = self.sent(provider())
        self.assertEqual((body["reasoning_effort"], body["max_tokens"], body["temperature"]), ("none", 800, 0.2))

    def test_a_config_entry_can_change_or_drop_them(self):
        body = self.sent(provider(max_tokens=2000, reasoning_effort=None))
        self.assertEqual(body["max_tokens"], 2000)
        self.assertNotIn("reasoning_effort", body)

    def test_online_services_are_left_alone(self):
        body = self.sent(openai_compat.OpenAICompatProvider("o", {"base_url": "https://api.example/v1", "model": "m"}))
        for key in openai_compat.LOCAL_DEFAULTS:
            self.assertNotIn(key, body)

    def test_a_server_that_rejects_the_thinking_switch_is_asked_again(self):
        bodies = []
        def urlopen(req, timeout):
            bodies.append(json.loads(req.data))
            if "reasoning_effort" in bodies[-1]:
                raise openai_compat.urllib.error.HTTPError(req.full_url, 400, "bad", {}, io.BytesIO(b'{"error": "model does not support thinking"}'))
            return io.BytesIO(json.dumps(reply("hi")).encode())
        with mock.patch.object(openai_compat.urllib.request, "urlopen", urlopen):
            provider()._post([])
        self.assertEqual(len(bodies), 2)
        self.assertNotIn("reasoning_effort", bodies[1])

    def test_more_time(self):
        self.assertEqual((provider().timeout, halt.seconds({}, True), halt.seconds({}, False)), (300, 360, 180))

    def events(self, response):
        p = provider()
        with mock.patch.object(p, "_post", return_value=response), mock.patch.object(openai_compat, "save_session", return_value="s"), \
                mock.patch.object(openai_compat, "tool_definitions", return_value=[]):
            return list(p.run(AgentRequest(command="q", packet={}, window_address="0x0")))

    def test_an_empty_answer_says_so(self):
        end = self.events(reply("  "))[-1]
        self.assertEqual(end["type"], "error")
        shown = errors.plain(end["message"], provider(), check=self.fail)
        self.assertIn("did not get an answer", shown["message"])
        self.assertFalse(shown["fix"])

    def test_a_cut_off_answer_says_so(self):
        self.assertIn("keep it short", self.events(reply("Once upon a", "length"))[-1]["text"])


class Lessons(unittest.TestCase):
    def cfg(self, name):
        return {**config.DEFAULTS, "provider": name, "explainers": "auto"}

    def test_off_without_claude_and_back_with_it(self):
        self.assertEqual(access.explainers(self.cfg("ollama")), "never")
        self.assertEqual(access.explainers(self.cfg("claude")), "auto")
        self.assertNotIn("explain_in_3d", access.allowed(["explain_in_3d", "screenshot"], self.cfg("ollama")))

    def test_the_tool_refuses_even_if_called(self):
        with mock.patch.object(config, "load", return_value=self.cfg("ollama")), mock.patch.object(tools, "_window", return_value=({}, None)), \
                mock.patch.object(tools, "_spawn_builder", side_effect=AssertionError("built")):
            with self.assertRaisesRegex(tools.ToolError, "need Claude"):
                tools.explain_in_3d("0x1", {"topic": "how a jet engine works"})

    def test_the_model_is_told_to_say_so(self):
        text = prompt.system_for("ask", lessons=False, claude=False, local=True)
        self.assertIn("they need Claude", text)
        self.assertIn("one or two short sentences", text)
        self.assertNotIn("they need Claude", prompt.system_for("ask"))

    def test_the_person_is_told(self):
        for name in ("Wizard.qml", "GoopPanel.qml"):
            with open(os.path.join(ROOT, "shell", name)) as f:
                qml = f.read()
            self.assertIn("3D lessons need Claude", qml, name)
            self.assertIn("experimental", qml, name)


class Choosing(unittest.TestCase):
    def test_online_services_are_coming_soon(self):
        for name in ("openai", "gemini", "grok", "openrouter", "custom", "lmstudio"):
            for out in (connect.use(name, key="sk-x", test=self.fail, urlopen=self.fail), connect.list_models(name, urlopen=self.fail)):
                self.assertIn("Coming soon", out["message"], name)

    def test_ollama_gets_a_variant_with_room_for_goop(self):
        asked = []
        def urlopen(req, timeout):
            asked.append((req.full_url, json.loads(req.data)))
            return io.BytesIO(b'{"status": "success"}')
        self.assertEqual(connect.prepare_ollama("http://localhost:11434/v1", "qwen3.5:2b-q4_K_M", urlopen), "goop-qwen3.5-2b-q4_k_m")
        url, body = asked[0]
        self.assertEqual((url, body["from"], body["parameters"]["num_ctx"]), ("http://localhost:11434/api/create", "qwen3.5:2b-q4_K_M", 16384))

    def test_use_switches_to_the_variant(self):
        saved = {}
        with mock.patch.object(config, "load", return_value=dict(config.DEFAULTS)), \
                mock.patch.object(connect.settings, "set_value", lambda k, v: saved.__setitem__(k, v)):
            out = connect.use("ollama", model="m:1b", test=lambda p: {"ok": True, "message": "ok"}, prepare=lambda url, m: "goop-m-1b")
        self.assertTrue(out["ok"], out)
        self.assertEqual(json.loads(saved["providers.ollama"])["model"], "goop-m-1b")
        self.assertEqual(saved["provider"], "ollama")
