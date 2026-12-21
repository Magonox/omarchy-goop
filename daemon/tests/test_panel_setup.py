"""The bar popup's "Run setup again" always opens the card, even when Goop is off, and says so on hover."""
import os
import unittest

PANEL = os.path.join(os.path.dirname(__file__), "..", "..", "shell", "GoopPanel.qml")


class RunSetupAgain(unittest.TestCase):
    def setUp(self):
        with open(PANEL, encoding="utf-8") as f:
            self.button = f.read().split('text: "Run setup again"', 1)[1].split("Button {", 1)[0]

    def test_hint_depends_on_whether_goop_is_on(self):
        self.assertIn('tooltipText: root.on ? "Opens the setup card again, from page 1." : "Turns Goop on and opens setup."', self.button)

    def test_turns_goop_on_then_opens_the_card_in_order(self):
        steps = ["set setup_version 0 &&", "set enabled true &&", 'goopctl" wizard true']
        places = [self.button.index(s) for s in steps]
        self.assertEqual(places, sorted(places))


if __name__ == "__main__":
    unittest.main()
