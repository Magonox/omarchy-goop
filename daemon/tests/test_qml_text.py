"""Omarchy's plugin rules for QML: no label may guess that its text is markup, and qmllint finds no duplicated id."""
import glob
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILES = sorted(glob.glob(os.path.join(ROOT, "shell", "**", "*.qml"), recursive=True))
# strings and comments are matched so that braces inside them are not counted
TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//[^\n]*|/\*.*?\*/|[{}]', re.S)

# the only labels that may draw markup: (file, format, what its block must contain)
MARKUP = [
    ("Goop.qml", "MarkdownText", "win.noImages("),      # the reply bubble and its width probe, images and HTML removed
    ("Wizard.qml", "StyledText", '"<b>" + modelData.t'),  # fixed sentences written in the file
]


def text_blocks(source):
    for m in re.finditer(r"(?<![\w.])Text\s*\{", source):
        depth = 0
        for t in TOKEN.finditer(source, m.end() - 1):
            depth += {"{": 1, "}": -1}.get(t.group(), 0)
            if depth == 0:
                yield source.count("\n", 0, m.start()) + 1, source[m.start():t.end()]
                break


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TextFormat(unittest.TestCase):
    def test_every_label_says_how_to_read_its_text(self):
        seen = 0
        for path in FILES:
            for line, block in text_blocks(read(path)):
                seen += 1
                where = f"{os.path.relpath(path, ROOT)}:{line}"
                found = re.search(r"textFormat:\s*Text\.(\w+)", block)
                self.assertIsNotNone(found, f"{where} has no textFormat (default AutoText loads markup)")
                if found.group(1) != "PlainText":
                    self.assertTrue(any(os.path.basename(path) == name and found.group(1) == fmt and needed in block
                                        for name, fmt, needed in MARKUP), f"{where} draws {found.group(1)}")
        self.assertGreater(seen, 50)


class Imports(unittest.TestCase):
    def test_omarchy_types_are_qualified(self):
        """Qt 6.12 has its own QtQuick.Color, so a bare name from qs.Commons can mean the wrong type."""
        for path in FILES:
            self.assertIsNone(re.search(r"^import qs\.Commons[ \t]*$", read(path), re.M), os.path.relpath(path, ROOT))


QMLLINT = shutil.which("qmllint") or shutil.which("qmllint", path="/usr/lib/qt6/bin")


@unittest.skipUnless(QMLLINT, "qmllint is not installed")
class Lint(unittest.TestCase):
    def test_no_duplicated_ids(self):
        out = subprocess.run([QMLLINT, *FILES], capture_output=True, text=True)
        self.assertNotIn("duplicate-ids", out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
