"""W1: the Stop button and the time limit."""
import io, json, os, signal, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

import agent
from goop import approvals, errors, halt

DAEMON = os.path.join(os.path.dirname(__file__), "..")
QML = os.path.join(DAEMON, "..", "shell", "Goop.qml")


def wait_for(check, seconds=5):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check():
            return True
        time.sleep(0.02)
    return False


class Cards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patch = mock.patch.object(approvals, "DIR", tmp.name)
        patch.start()
        self.addCleanup(patch.stop)

    def ask(self, address="0x1"):
        got = []
        t = threading.Thread(target=lambda: got.append(approvals.request(address, "type", "s", ttl=5, poll=0.02)), daemon=True)
        t.start()
        self.assertTrue(wait_for(lambda: halt.waiting_cards(address)))
        return t, got

    def test_stop_answers_waiting_cards_no_and_removes_them(self):
        t, got = self.ask()
        other, _ = self.ask("0x2")
        # in real use the asking process is ended before its files are taken away; here the thread reads the "no" at that moment
        with mock.patch.object(halt, "descendants", return_value=[]), mock.patch.object(halt, "end", lambda pids: t.join(5)):
            halt.cancel("0x1")
        self.assertEqual(got, [False])
        self.assertEqual(halt.waiting_cards("0x1"), [])
        self.assertEqual(len(halt.waiting_cards("0x2")), 1)
        approvals.answer(halt.waiting_cards("0x2")[0]["id"], False)
        other.join(5)

    def test_time_waiting_on_a_card_does_not_count(self):
        t, _ = self.ask()
        expired = threading.Event()
        limit = halt.Limit("0x1", 0.2, expired.set, tick=0.02)
        self.addCleanup(limit.close)
        self.assertFalse(expired.wait(0.5))
        approvals.answer(halt.waiting_cards("0x1")[0]["id"], True)
        t.join(5)
        self.assertTrue(expired.wait(2))

    def test_a_finished_question_never_expires(self):
        expired = threading.Event()
        halt.Limit("0x1", 0.2, expired.set, tick=0.02).close()
        self.assertFalse(expired.wait(0.5))


class Processes(unittest.TestCase):
    def start(self, code, *args):
        p = subprocess.Popen([sys.executable, "-I", "-c", code, *args], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdout.close()))
        return p

    def test_everything_started_ends_except_a_lesson(self):
        parent = self.start(
            "import subprocess, sys, time\n"
            "def child(*a): return subprocess.Popen([sys.executable, '-I', '-c', 'import time; time.sleep(30)', *a])\n"
            "a, b = child(), child('explain_run.py')\n"
            "print(a.pid, b.pid, flush=True)\n"
            "time.sleep(30)")
        plain, lesson = map(int, parent.stdout.readline().split())
        self.addCleanup(lambda: halt.end([lesson], wait=0.2))
        found = halt.descendants(parent.pid)
        self.assertIn(plain, found)
        self.assertNotIn(lesson, found)
        halt.end(found, wait=0.5)
        self.assertTrue(wait_for(lambda: not halt._alive(plain)))
        self.assertTrue(halt._alive(lesson))

    def test_one_that_ignores_the_request_is_killed(self):
        p = self.start("import signal, time\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\nprint('up', flush=True)\ntime.sleep(30)")
        p.stdout.readline()
        halt.end([p.pid], wait=0.2)
        self.assertEqual(p.wait(5), -signal.SIGKILL)


class Agent(unittest.TestCase):
    def test_the_limit_has_the_last_word(self):
        out = io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(agent, "_over", threading.Event()), \
                mock.patch.object(errors, "remember"), mock.patch.object(halt, "cancel") as cancel, mock.patch.object(os, "_exit"):
            agent.too_slow("0x1", None)
            agent.emit({"type": "error", "message": "claude exited with code -15"})
        lines = [json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual(len(lines), 1)
        self.assertIn("too long", lines[0]["message"])
        self.assertFalse(lines[0]["fix"])
        cancel.assert_called_once_with("0x1")

    def test_limit_setting(self):
        self.assertEqual(halt.seconds({"question_timeout": 600}), 600)
        for odd in (None, 0, -5, "600", True):
            self.assertEqual(halt.seconds({"question_timeout": odd}), halt.LIMIT, odd)


class Button(unittest.TestCase):
    def test_stop_is_offered_while_working_and_takes_clicks(self):
        with open(QML) as f:
            qml = f.read()
        for part in ('text: "Stop"', "visible: bub.visible && gp.busy", "stopRow.visible ? stopRow", "agent.running = false",
                     "if (!busy) return;"):
            self.assertIn(part, qml)
