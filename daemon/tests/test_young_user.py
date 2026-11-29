"""K4: the "young user" setting reaches the model's instructions, with any provider."""
import os, unittest
from unittest import mock

from goop import config, settings
from goop.agent import prompt

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")


def source(path):
    with open(os.path.join(ROOT, path)) as f:
        return f.read()


class YoungUser(unittest.TestCase):
    def test_off_by_default_and_only_true_or_false(self):
        self.assertIs(config.DEFAULTS["young_user"], False)
        self.assertIs(settings.parse("young_user", "true"), True)
        self.assertIs(settings.parse("young_user", "false"), False)
        for bad in ("yes", "1", "", "null"):
            with self.assertRaises(ValueError, msg=bad):
                settings.parse("young_user", bad)

    def test_instructions_are_added_only_when_on(self):
        for level in ("look", "ask", "ask_all"):
            self.assertNotIn("YOUNG USER", prompt.system_for(level))
            on = prompt.system_for(level, young=True)
            for rule in ("YOUNG USER", "trusted grown-up", "full name, address, school", "You are an AI"):
                self.assertIn(rule, on)

    def test_the_agent_passes_the_setting_on(self):
        self.assertIn('young=cfg.get("young_user") is True', source("daemon/agent.py"))

    def test_both_switches_exist(self):
        for path in ("shell/Wizard.qml", "shell/GoopPanel.qml"):
            self.assertIn('"young_user"', source(path), path)
        self.assertIn("c.young_user === true", source("shell/Goop.qml"))
