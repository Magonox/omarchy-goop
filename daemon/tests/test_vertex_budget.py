"""A model sheet comes from a model reply, which page notes can influence: building it must stop at the vertex limits, not measure afterwards."""
import os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from goop.explainer import blueprint, solids, vocab

RING = {"shape": "ring", "center": [0, 0, 0], "axis": "z", "radius": 1, "tube": 0.1}                        # 560 vertices
RADIAL = {"shape": "radial", "center": [0, 0, 0], "axis": "z", "count": 64, "item": RING}                  # 35,840 vertices


def counting():
    return mock.patch.object(solids, "rotate_about", wraps=solids.rotate_about)


def sheet(n, features):
    return {"parts": [{"id": f"p{k}", "kind": "solid", "features": features} for k in range(n)]}


class Budget(unittest.TestCase):
    def test_the_worst_case_stops_before_the_copies_over_the_limit_are_made(self):
        with counting() as turn, self.assertRaises(ValueError) as cm:
            solids.compile_component([RADIAL] * solids.LIMITS["features"])
        self.assertIn("too many triangles", str(cm.exception))
        self.assertIn("feature 3", str(cm.exception))
        self.assertEqual(turn.call_count, 2 * 63)                       # two radials fit; the third is refused before its first copy

    def test_one_radial_over_the_limit_makes_no_copies(self):
        item = {"shape": "revolve", "base": [0, 0, 0], "axis": "y", "profile": [[1, k / 10] for k in range(24)]}
        with counting() as turn, mock.patch.dict(solids.LIMITS, {"vertices": 5000}), self.assertRaises(ValueError):
            solids.compile_component([{**RADIAL, "item": item}])
        self.assertEqual(turn.call_count, 0)

    def test_a_component_at_the_limit_is_still_built(self):
        with mock.patch.dict(solids.LIMITS, {"vertices": 560}):
            self.assertEqual(len(solids.compile_component([RING])), 1)
            with self.assertRaises(ValueError):
                solids.compile_component([RING, RING])

    def test_all_components_of_a_sheet_share_one_budget(self):
        out, errs = blueprint.resolve(sheet(vocab.LIMITS["parts"][1], [RADIAL, RADIAL]))            # 71,680 each: fine alone
        built = sum(len(m["p"]) // 3 for p in out["parts"] for m in p.get("_meshes", []))
        self.assertLessEqual(built, solids.LIMITS["model_vertices"])
        self.assertTrue(any("too many triangles" in e for e in errs))

    def test_parts_past_the_part_limit_are_not_built(self):
        out, _ = blueprint.resolve(sheet(vocab.LIMITS["parts"][1] + 5, [RING]))
        self.assertEqual(sum("_meshes" in p for p in out["parts"]), vocab.LIMITS["parts"][1])


if __name__ == "__main__":
    unittest.main()
