"""K3: what of a window reaches the model, by the access setting and the privacy block list."""
import copy, functools, json, os, sys, tempfile, unittest
from unittest import mock

import agent
from goop import config, packet, tools

CFG = {**config.DEFAULTS}
BROWSER = {"address": "0x1", "class": "chromium", "title": "Welcome - Chromium", "workspace": {"id": 1}}
PKT = {"version": 1, "ts": 0, "app_type": "terminal", "window": {"address": "0x1", "class": "foot", "title": "t", "pid": 5},
       "screenshot": None, "adapter": "terminal", "confidence": "high", "notes": [],
       "context": {"terminal_text": "SECRET-TEXT", "project": {"cwd": "/p", "files": ["SECRET-NAME"], "claude_md": "SECRET-NOTES",
                                                               "git": {"branch": "main"}}}}


def share(level, answer=True, **extra):
    cfg = {**CFG, "access": level, **extra}
    ask = mock.Mock(return_value=answer)
    return agent.share(copy.deepcopy(PKT), "0x1", cfg, ask=ask), ask


class Share(unittest.TestCase):
    def test_ask_first_sends_without_a_card(self):
        pkt, ask = share("ask")
        ask.assert_not_called()
        self.assertEqual(pkt, PKT)

    def test_ask_for_everything_shows_one_card_naming_what_goes(self):
        pkt, ask = share("ask_all")
        ask.assert_called_once()
        detail = ask.call_args.args[3]
        for part in ("file", "terminal", "change history"):
            self.assertIn(part, detail)
        self.assertNotIn("claude_md", pkt["context"]["project"])     # file contents never go along by themselves at this level

    def test_saying_no_sends_only_the_name(self):
        pkt, _ = share("ask_all", answer=False)
        self.assertNotIn("SECRET", str(pkt))
        self.assertEqual(pkt["window"], {"address": "0x1", "class": "foot", "title": "t"})

    def test_reading_off_drops_the_notes_file(self):
        pkt, ask = share("ask", read_files="off")
        ask.assert_not_called()
        self.assertNotIn("SECRET-NOTES", str(pkt))
        self.assertIn("SECRET-NAME", str(pkt))


class NothingSlipsPast(unittest.TestCase):
    def ask_all(self, context):
        ask = mock.Mock(return_value=False)
        pkt = copy.deepcopy(PKT) | {"context": context}
        out = agent.share(pkt, "0x1", {**CFG, "access": "ask_all"}, ask=ask)
        return out, ask

    def test_an_empty_folder_still_asks_and_names_it(self):
        out, ask = self.ask_all({"program": None, "project": {"cwd": "/home/x/secret-project", "files": [], "markers": []}})
        self.assertIn("/home/x/secret-project", ask.call_args.args[3])
        self.assertNotIn("secret-project", str(out["context"]))

    def test_details_without_a_sentence_still_ask(self):
        _, ask = self.ask_all({"something_new": 1})
        ask.assert_called_once()

    def test_other_windows_are_never_sent_even_after_yes(self):
        context = {"project": {"cwd": "/p", "claude_session": {"path": "/OTHER-SESSION"}}, "other_terminals": ["/OTHER-TERMINAL"],
                   "alternatives": ["/OTHER-FOLDER"], "resume": {"cwd": "/OTHER-RESUME"}}
        out = agent.share(copy.deepcopy(PKT) | {"context": context}, "0x1", {**CFG, "access": "ask_all"}, ask=lambda *a, **k: True)
        self.assertNotIn("OTHER", str(out))

    def test_no_card_when_only_the_name_would_go(self):
        _, ask = self.ask_all({})
        ask.assert_not_called()


class AfterNo(unittest.TestCase):
    def test_looking_tools_refuse_without_a_card(self):
        with mock.patch.dict(os.environ, {packet.NOT_SHARED: "1"}), mock.patch.object(tools, "_audit"), \
                mock.patch.object(tools.approvals, "request") as card:
            for name in sorted(tools.LOOKING):
                with self.assertRaisesRegex(tools.ToolError, "said no", msg=name):
                    tools.call(name, "0x1")
        card.assert_not_called()
        self.assertTrue(tools.LOOKING <= set(tools.TOOLS))

    def test_the_card_names_a_home_folder_once_and_short(self):
        cwd = os.path.join(os.path.expanduser("~"), "homework")
        lines = packet.describe_content({"context": {"project": {"cwd": cwd, "files": ["a", "b"]}}})
        self.assertEqual(lines, ["The folder you are in: ~/homework", "The names of 2 files and folders in it"])


class DenyList(unittest.TestCase):
    PAGE = {"ok": True, "title": "Welcome", "url": "https://www.mybank.example/account", "text": "BALANCE"}

    def test_page_address_blocks_the_packet(self):
        with mock.patch.object(config, "load", return_value=CFG), mock.patch.object(packet.browser, "read", return_value=self.PAGE):
            pkt = packet.build(BROWSER | {"pid": 1, "at": [0, 0], "size": [1, 1], "floating": False}, shots=False)
        self.assertEqual(pkt["app_type"], "denied")
        self.assertNotIn("BALANCE", str(pkt))

    def test_page_address_blocks_a_screenshot(self):
        with mock.patch.object(config, "load", return_value=CFG), mock.patch.object(tools, "_visible_window", return_value=BROWSER), \
                mock.patch.object(tools.browser_adapter, "read", return_value=self.PAGE), \
                mock.patch.object(tools.screenshot, "capture") as capture:
            with self.assertRaisesRegex(tools.ToolError, "deny list"):
                tools.take_screenshot("0x1")
        capture.assert_not_called()


class Tools(unittest.TestCase):
    def test_reading_again_and_listing_ask_at_ask_for_everything(self):
        cfg = {**CFG, "access": "ask_all"}
        no = tools.ToolError("declined")
        with mock.patch.object(config, "load", return_value=cfg), mock.patch.object(tools, "_window", return_value=(BROWSER, [1])), \
                mock.patch.object(packet, "build", return_value=copy.deepcopy(PKT)), mock.patch.object(tools, "_scope", return_value="/p"), \
                mock.patch.object(tools, "_approve", side_effect=no), mock.patch.object(tools.actions, "list_dir") as ls:
            for call in (lambda: tools.read_context("0x1"), lambda: tools.list_files("0x1", {})):
                with self.assertRaises(tools.ToolError):
                    call()
        ls.assert_not_called()


class WholeQuestion(unittest.TestCase):
    """agent.main with a fake model: what actually reaches the provider when the user says no."""

    def test_no_at_ask_for_everything(self):
        seen = []

        class Fake:
            name = "fake"

            def run(self, req):
                seen.append(req)
                return iter(())

        window = {"address": "0x1", "class": "foot", "title": "t", "mapped": True}
        pkt = copy.deepcopy(PKT)
        pkt["context"]["project"]["is_project"] = True
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ), \
                mock.patch.object(config, "load", return_value={**CFG, "access": "ask_all"}), \
                mock.patch.object(agent.hypr, "snapshot", return_value=([window], [1])), \
                mock.patch.object(agent.registry, "get", return_value=Fake()), \
                mock.patch.object(packet, "build", return_value=pkt), \
                mock.patch.object(agent, "RUN_DIR", tmp), \
                mock.patch.object(agent.approvals, "request", return_value=False), \
                mock.patch.object(sys, "argv", ["agent.py", "--address", "0x1", "--command", "hello"]), \
                mock.patch.object(agent, "emit"), \
                mock.patch.object(agent, "share", functools.partial(agent.share, ask=lambda *a, **k: False)):
            agent.main()
            with open(seen[0].mcp_config) as f:
                mcp = json.load(f)
        req, = seen
        self.assertNotIn("SECRET", req.prompt)
        self.assertIn("hello", req.prompt)
        self.assertEqual(req.cwd, tmp)              # not the project folder: Claude would read its notes file itself
        self.assertFalse(req.read_paths)
        self.assertIn(packet.NOT_SHARED, mcp["mcpServers"]["goop"]["env"])      # and the tool server is told too
