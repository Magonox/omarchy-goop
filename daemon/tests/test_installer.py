"""W1: installing an extra shows plain steps, and a failure says something a person can act on."""
import io, os, stat, tempfile, unittest
from unittest import mock

from goop import installer

WIZARD = os.path.join(installer.ROOT, "shell", "Wizard.qml")


class Fake:
    def __init__(self, output, code):
        self.stdout, self.code = io.StringIO(output), code

    def wait(self):
        return self.code


class Run(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patch = mock.patch.object(installer, "LOG_DIR", tmp.name)
        patch.start()
        self.addCleanup(patch.stop)

    def run_with(self, output, code=0, what="voice"):
        said = []
        installer.run(what, said.append, popen=lambda *a, **k: Fake(output, code))
        return said

    def test_steps_instead_of_installer_output(self):
        said = self.run_with("\033[1mVoice: Piper venv in /x\033[0m\nCollecting piper\n\033[1mVoice model: v\033[0m\n"
                             "\033[1mVoice input: Moonshine speech model\033[0m\n")
        self.assertEqual([e["message"][:11] for e in said[1:-1]], ["Step 1 of 3", "Step 2 of 3", "Step 3 of 3"])
        self.assertNotIn("Collecting", str(said))
        self.assertTrue(said[-1]["ok"])

    def test_the_markers_are_still_what_setup_sh_prints(self):
        script, steps, _ = installer.EXTRAS["voice"]
        with open(script) as f:
            text = f.read()
        for marker, _message in steps:
            self.assertIn(marker, text)
        self.assertIn(installer.NO_LISTENING, text)
        for script, _steps, _done in installer.EXTRAS.values():
            self.assertTrue(os.path.isfile(script), script)

    def test_failures_in_plain_words_with_the_log_kept_private(self):
        for output, words in (
                ("WARNING: Retrying after NewConnectionError\nERROR: Could not find a version that satisfies piper-tts\n", "Check the internet"),
                ("OSError: [Errno 28] No space left on device\n", "free space"),
                ("mkdir: Permission denied\n", "did not let me save"),
                ("ERROR: No matching distribution found for piper-tts\n", "cannot run the voice"),
                ("Segmentation fault\n", "It did not finish")):
            end = self.run_with(output, code=1)[-1]
            self.assertFalse(end["ok"], output)
            self.assertIn(words, end["message"], output)
            self.assertNotIn(output.split()[0], end["message"])
            with open(installer.log_path("voice")) as f:
                self.assertEqual(f.read(), output)
        self.assertEqual(stat.S_IMODE(os.stat(installer.log_path("voice")).st_mode), 0o600)

    def test_a_listening_part_that_did_not_download_is_not_called_done(self):
        end = self.run_with("! could not download the speech model (voice input will try again when first used)\n")[-1]
        self.assertFalse(end["ok"])
        self.assertIn("listening part", end["message"])

    def test_a_script_that_cannot_start(self):
        said = []
        def broken(*a, **k):
            raise OSError("no bash")
        installer.run("pagereader", said.append, popen=broken)
        self.assertFalse(said[-1]["ok"])

    def test_the_card_uses_it(self):
        with open(WIZARD) as f:
            qml = f.read()
        for part in ('"/install.py"', 'text: "Try again"', 'wz.installResult.ok ? "#6fcf8a" : wz.accent'):
            self.assertIn(part, qml)
        self.assertNotIn("terminal docs", qml)

    def test_the_bar_button_opens_the_card_not_a_terminal(self):
        with open(os.path.join(installer.ROOT, "shell", "GoopPanel.qml")) as f:
            panel = f.read()
        self.assertNotIn("xdg-terminal-exec", panel)
        self.assertIn('"/bin/goopctl", "setup"', panel)
        with open(os.path.join(installer.ROOT, "shell", "Goop.qml")) as f:
            self.assertIn("function setup(): void { win.openSetup(2); }", f.read())
