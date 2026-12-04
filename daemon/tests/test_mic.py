"""W1: Talk never sits on "Starting the microphone..." for ever, and a failed listen says so."""
import os, unittest

QML = os.path.join(os.path.dirname(__file__), "..", "..", "shell", "Goop.qml")


class Talk(unittest.TestCase):
    def setUp(self):
        with open(QML) as f:
            self.qml = f.read()

    def part(self, start, end):
        return self.qml.split(start, 1)[1].split(end, 1)[0]

    def test_a_program_that_cannot_start_is_noticed(self):
        speech = self.part("id: stt\n", "// --- cursor feed")
        self.assertIn("onRunningChanged: if (!running", speech)
        self.assertIn("win.sttFailed(", speech)

    def test_loading_has_a_time_limit(self):
        self.assertIn('win.sttFailed("not ready after 30 seconds")', self.qml)

    def test_failing_offers_typing_and_does_not_stick_after_an_install(self):
        failed = self.part("function sttFailed(why)", "Timer {")
        for part in ('sttState = "off"', "sttWanted = false", "askAddr = a"):
            self.assertIn(part, failed)
        self.assertIn('sttState = "idle"', self.part("function reloadVoice()", "Timer {"))

    def test_the_box_says_what_happened(self):
        for words in ("I can't hear you yet", "I did not hear anything", "The microphone did not work", ': win.sttNote !== "" ? win.sttNote'):
            self.assertIn(words, self.qml)

    def test_talk_and_type_leave_with_their_goop(self):
        ask = self.part('readonly property var spot: win.spotOf(win.askAddr !== ""', "onVisibleChanged")
        for part in ("!(spot && spot.vis)", 'win.askAddr = ""; win.chooseAddr = "";'):
            self.assertIn(part, ask)
