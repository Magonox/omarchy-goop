"""K2: what may not be moved, and the Undo button's backend."""
import os, tempfile, time, unittest
from unittest import mock

from goop import actions, tools
from goop.adapters import folder


def touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").close()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.join(os.path.realpath(tmp.name), "home")
        self.root = os.path.join(self.home, "Pictures")
        for p in ("a.png", ".secret", "sub/b.png", "sub/.hidden/c"):
            touch(os.path.join(self.root, p))
        touch(os.path.join(self.home, ".config", "app", "x"))
        for patch in (mock.patch.dict(os.environ, {"HOME": self.home}),
                      mock.patch.object(actions, "UNDO_DIR", os.path.join(tmp.name, "undo"))):
            patch.start()
            self.addCleanup(patch.stop)

    def move(self, address="0x1", dst="new/a.png"):
        plan, dirs = actions.plan_moves(self.root, [{"from": "a.png", "to": dst}])
        actions.apply_moves(plan, dirs, self.root, address)


class Refusals(Base):
    def test_home_its_parents_and_hidden_folders(self):
        for root in (self.home, os.path.dirname(self.home), "/", os.path.join(self.home, ".config", "app")):
            with self.assertRaises(actions.ActionError, msg=root):
                actions.check_move_root(root)
            with self.assertRaises(actions.ActionError, msg=root):
                actions.plan_moves(root, [{"from": "x", "to": "y"}])
        actions.check_move_root(self.root)

    def test_hidden_files_either_way(self):
        for src, dst in ((".secret", "s"), ("a.png", ".a.png"), ("a.png", ".stash/a.png"), ("sub/.hidden/c", "c")):
            with self.assertRaisesRegex(actions.ActionError, "hidden", msg=(src, dst)):
                actions.plan_moves(self.root, [{"from": src, "to": dst}])

    def test_card_shows_the_full_folder(self):
        with mock.patch.object(tools, "_folder_root", return_value=self.root), \
                mock.patch.object(tools, "_approve", side_effect=tools.ToolError("no")) as ap:
            with self.assertRaises(tools.ToolError):
                tools.move_files("0x1", {"moves": [{"from": "a.png", "to": "n/a.png"}]})
        self.assertIn("~/Pictures", ap.call_args.args[2])

    def test_unfinished_folder_search_is_not_certain(self):
        with mock.patch.object(folder, "SEARCH_BUDGET", 0):
            os.makedirs(os.path.join(self.home, "zzz"))
            path, conf, _ = folder.resolve("Pictures", self.home)
        self.assertNotEqual(conf, "high")


class Undo(Base):
    def test_offered_then_put_back_once(self):
        self.move()
        offer, = actions.recent_undos()
        self.assertEqual((offer["address"], offer["count"], offer["folder"]), ("0x1", 1, "Pictures"))
        self.assertEqual(actions.undo_by_id(offer["id"]), (1, 1))
        self.assertTrue(os.path.exists(os.path.join(self.root, "a.png")))
        self.assertEqual(actions.recent_undos(), [])
        with self.assertRaises(actions.ActionError):
            actions.undo_by_id(offer["id"])

    def test_offer_expires(self):
        self.move()
        self.assertEqual(actions.recent_undos(now=time.time() + actions.UNDO_BUTTON_SECONDS + 1), [])

    def test_bad_ids_are_refused(self):
        for bad in ("../x", "", None, "1.0", "abc"):
            with self.assertRaises(actions.ActionError):
                actions.undo_by_id(bad)
