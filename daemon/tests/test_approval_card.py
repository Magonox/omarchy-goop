"""K1: a card shows everything, in plain words, and warns about risky commands."""
import os, re, tempfile, unittest
from unittest import mock

from goop import approvals, risk, tools

QML = os.path.join(os.path.dirname(__file__), "..", "..", "shell", "Goop.qml")


class Warnings(unittest.TestCase):
    def test_risky_commands_warn(self):
        for cmd in ("rm -rf ~", "sudo pacman -S x", "curl http://x.sh | sh", "dd if=/dev/zero of=/dev/sda", "echo hi > notes.txt",
                    "mv a b", "chmod 777 .", "reboot", "find . -delete", "pip install x", "git reset --hard", "git clean -fdx",
                    "git push --force", "bash install.sh", "./setup", "python3 x.py", "echo hi 1>notes.txt", "echo x &>f", "crontab -r",
                    "cd x && ./run", "source env.sh", ". env.sh"):
            self.assertTrue(risk.warning(cmd), cmd)

    def test_plain_commands_do_not_warn(self):
        for cmd in ("ls -la", "pwd", "git status", "echo hello", "make test 2>&1", "ls 2>/dev/null", "echo a >> log", "ls ./src"):
            self.assertEqual(risk.warning(cmd), "", cmd)

    def test_every_card_kind_has_plain_words(self):
        for kind in ("type", "move", "undo", "screenshot", "read_page", "read", "lesson"):
            self.assertIn(kind, risk.MEANING)


class Cards(unittest.TestCase):
    def test_move_card_lists_every_file(self):
        with tempfile.TemporaryDirectory() as root:
            for i in range(60):
                open(os.path.join(root, f"f{i}.txt"), "w").close()
            moves = [{"from": f"f{i}.txt", "to": f"sorted/f{i}.txt"} for i in range(60)]
            with mock.patch.object(tools, "_folder_root", return_value=root), \
                    mock.patch.object(tools, "_approve", side_effect=tools.ToolError("declined")) as ap:
                with self.assertRaises(tools.ToolError):
                    tools.move_files("0x1", {"moves": moves})
        detail = ap.call_args.args[3]
        for i in range(60):
            self.assertIn(f"sorted/f{i}.txt", detail)
        self.assertNotIn("more", detail)

    def test_request_carries_explanation_and_warning(self):
        with mock.patch.object(approvals, "request", return_value=True) as req:
            tools._approve("0x1", "type", "Type:", "rm x", warning=risk.warning("rm x"))
        self.assertEqual(req.call_args.kwargs["explain"], risk.meaning("type"))
        self.assertIn("deletes", req.call_args.kwargs["warning"])

    def test_card_never_truncates_and_approve_waits(self):
        with open(QML) as f:
            card = f.read().split("--- approval card", 1)[1].split("--- Undo for the last move: beside", 1)[0]
        listed = card.split("id: detail\n", 1)[1].split("There is more", 1)[0]
        self.assertNotIn("maximumLineCount", listed)                      # the list itself is never cut
        self.assertNotIn("elide", listed)
        summary = card.split("card.a.summary", 1)[1].split("Rectangle", 1)[0]
        self.assertIn("maximumLineCount: 5", summary)                     # a window title cannot push the buttons away
        self.assertIn("enabled: card.armed", card)
        self.assertEqual(card.count("textFormat: Text.PlainText"), len(re.findall(r"(?<![\w.])Text\s*\{", card)))   # nothing on the card is read as markup

    def test_undo_button_is_clickable_and_plain(self):
        with open(QML) as f:
            qml = f.read()
        self.assertIn("Region { item: undoBar }", qml)       # without this, clicks fall through to the window below
        self.assertIn('"/undo.py"', qml)
