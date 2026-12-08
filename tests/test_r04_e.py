"""Verify the E island replaces the original wall line and preserves the hall route."""

from itertools import pairwise
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from geometry import overlap, segment_hits
from r04 import PAPER_UNIT, load_plan, read_data
from r04_d import trial_plan
from r04_e import outputs


class SchemeEIslandTest(unittest.TestCase):
    def setUp(self):
        self.base = load_plan()
        self.d_data = read_data("r04-d")
        self.trial = read_data("r04-e")
        self.plan = trial_plan(self.base, self.d_data, self.trial, fallback=True)

    def test_island_follows_the_centerline_and_fits_between_the_opening_ends(self):
        island = next(item for item in self.plan.furniture if item["id"] == self.trial["island_id"])
        work = next(item for item in self.plan.scheme["operation_envelopes"] if item["id"] == "O-E-IS01")
        w32 = next(wall["box"] for wall in self.base.walls if wall["id"] == "W32")
        self.assertEqual([item["wall_id"] for item in self.trial["openings"]], ["W32"])
        island_x, island_y, island_width, island_depth = self.plan.box(island["box"])
        length_mm, depth_mm = island["size_mm"]
        self.assertEqual([round(island_width * PAPER_UNIT), round(island_depth * PAPER_UNIT)],
                         [depth_mm, length_mm])
        axis = self.base.x(w32[0] + w32[2] / 2)
        self.assertAlmostEqual(island_x + island_width / 2, axis, places=4)
        _, opening_y, _, opening_depth = self.plan.box(self.trial["openings"][0]["box"])
        north_gap = (island_y - opening_y) * PAPER_UNIT
        south_gap = (opening_y + opening_depth - island_y - island_depth) * PAPER_UNIT
        self.assertEqual([round(north_gap, -1), round(south_gap, -1)], self.trial["island_end_gaps_mm"])
        self.assertTrue(all(not overlap(occupied["box"], wall["box"])
                            for occupied in (island, work) for wall in self.plan.walls
                            if wall["status"] != "remove"))
        for name, text in outputs(self.base, self.d_data, self.trial).items():
            if name.endswith(".svg"):
                labels = {node.text for node in ElementTree.fromstring(text).iter("{http://www.w3.org/2000/svg}text")}
                self.assertIn(island["id"], labels)
                self.assertNotIn("900 × 900", text)

    def test_existing_route_uses_d09_and_does_not_cross_the_w32_opening(self):
        route = next(item for item in self.trial["route_trials"] if item.get("kind") == "existing")
        points = list(map(self.plan.point, route["points"]))
        opening = self.plan.box(self.trial["openings"][0]["box"])
        self.assertFalse(any(segment_hits(opening, start, end) for start, end in pairwise(points)))
        d09 = next(item for item in self.plan.doors if item["id"] == "D09")
        (left, y), (right, _) = map(self.plan.point, d09["span"])
        self.assertTrue(any(segment_hits((left, y, right-left, 0), start, end)
                            for start, end in pairwise(points)))
        for section in ("walls", "furniture", "equipment", "operation_envelopes", "equipment_openings"):
            for item in self.plan.scheme[section]:
                if item.get("status") == "remove" or item.get("stacked_on"):
                    continue
                with self.subTest(occupied=item["id"]):
                    box = self.plan.box(item["box"])
                    self.assertFalse(any(segment_hits(box, start, end)
                                         for start, end in pairwise(points)))


if __name__ == "__main__":
    unittest.main()
