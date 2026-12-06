"""Regression cases for floor connectivity, door angle and R02 fit decisions."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit import audit_errors, fit_checks, inspect_routes, route_blockers, station_result, walking_floor
from geometry import covered_by_floor, movement_boxes, route_crosses_threshold, segment_hits
from rebuild import issue_rows


class GeometryTests(unittest.TestCase):
    def test_union_covers_seam_and_detects_void(self):
        self.assertTrue(covered_by_floor((0, 0, 4, 2), [(0, 0, 2, 2), (2, 0, 2, 2)]))
        self.assertFalse(covered_by_floor((0, 0, 4, 2), [(0, 0, 2, 2), (2.05, 0, 2, 2)]))

    def test_crossing_requires_both_sides_and_valid_aperture(self):
        door = {"span": [[2, 0], [2, 4]], "threshold": [1.5, 1, 1, 2]}
        self.assertTrue(route_crosses_threshold([[0, 2], [2, 2], [4, 2]], door))
        self.assertTrue(route_crosses_threshold([[0, 2], [4, 2]], door))
        self.assertFalse(route_crosses_threshold([[0, 2], [2, 2], [0, 2]], door))
        self.assertFalse(route_crosses_threshold([[0, 0.9], [4, 0.9]], door))
        self.assertFalse(route_crosses_threshold([[4, 2], [2, 2]], door))

    def test_disconnected_patches_reject_continuous_route(self):
        route = {"points": [[1, 2], [7, 2]]}
        floor = [(0, 0, 3, 4), (4, 0, 4, 4)]
        self.assertEqual(route_blockers(route, 1, floor, [], []), ["有效地面外"])
        self.assertEqual(route_blockers(route, 1, floor + [(2.5, 1, 2, 2)], [], []), [])

    def test_corner_envelope_and_diagonal_rejection(self):
        route = {"points": [[2, 2], [5, 2], [5, 5]]}
        self.assertEqual(list(movement_boxes(route["points"], 2)), [[1, 1, 5, 2], [4, 1, 2, 5]])
        self.assertIn("W", route_blockers(route, 2, [(0, 0, 7, 7)], [("W", (5.5, 2.5, .2, .2))], []))
        with self.assertRaises(ValueError):
            list(movement_boxes([[0, 0], [1, 1]], 2))

    def test_door_line_detects_corner_and_hardware_margin(self):
        self.assertFalse(segment_hits((0, 0, 1, 1), (1.5, 0), (1.5, 2)))
        self.assertTrue(segment_hits((0, 0, 1, 1), (1.5, 0), (1.5, 2), .6))
        self.assertTrue(segment_hits((0, 0, 1, 1), (-1, 2), (2, -1)))


class R02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((ROOT / "data/layout.json").read_text(encoding="utf-8"))
        cls.spec = json.loads((ROOT / "data/audit.json").read_text(encoding="utf-8"))
        cls.analysis = inspect_routes(cls.model, cls.spec)
        cls.outcomes = cls.analysis[1]

    def test_model_invariants_and_scene_expectations(self):
        self.assertEqual(issue_rows(self.model)[0], [])
        self.assertEqual(audit_errors(self.model, self.spec, self.analysis), [])

    def test_all_seats_and_large_chairs_keep_bedroom_route(self):
        for key in ("T02", "T03", "T11"):
            with self.subTest(route=key):
                self.assertEqual(self.outcomes["active"][key]["blockers"], [])
                self.assertEqual(self.outcomes["larger"][key]["blockers"], [])
        self.assertIn("原北椅1", self.outcomes["r01"]["T03"]["blockers"])
        self.assertIn("偏移东椅1", self.outcomes["shifted"]["T03"]["blockers"])

    def test_unknown_line_bypass_and_kitchen_turn_are_separate(self):
        self.assertIn("U1", self.outcomes["straight"]["T08"]["blockers"])
        self.assertIn("U2", self.outcomes["straight"]["T03"]["blockers"])
        self.assertEqual(self.outcomes["active"]["T08"]["blockers"], [])
        self.assertEqual(self.outcomes["active"]["T13"]["blockers"], [])
        self.assertEqual(self.outcomes["active"]["T15"]["blockers"], ["D03", "K01"])
        self.assertEqual(self.outcomes["left_hinge"]["T16"]["blockers"], [])

    def test_narrow_door_and_partial_opening_are_not_passes(self):
        for key in ("T09", "T10"):
            self.assertLess(self.outcomes["base"][key]["width_mm"], 650)
        self.assertIn("D11", self.outcomes["door75"]["T01"]["blockers"])
        self.assertLess(self.outcomes["smaller"]["T02"]["width_mm"], self.outcomes["active"]["T02"]["width_mm"])

    def test_bay_and_unknown_balcony_edges_do_not_bridge_floor(self):
        floor = walking_floor(self.model)
        self.assertFalse(covered_by_floor([70, 145, 5, 5], floor))
        self.assertFalse(covered_by_floor([350, 79, 10, 5], floor))
        self.assertFalse(covered_by_floor([448, 79, 10, 5], floor))
        sample = {"box": [350, 79, 10, 5], "axis": 0, "target_mm": 300}
        self.assertIn("有效地面外", station_result(sample, self.model)[2])

    def test_floor_gap_at_door_regresses_a_route(self):
        model = deepcopy(self.model)
        door = next(item for item in model["openings"] if item["id"] == "D10")
        door.pop("threshold")
        _, result, _ = inspect_routes(model, self.spec)
        self.assertIn("有效地面外", result["base"]["T01"]["blockers"])

    def test_fit_checks_keep_both_positive_and_negative_witnesses(self):
        observed = {case["id"]: hits for case, hits in fit_checks(self.model, self.spec)}
        self.assertEqual(observed["F01"], [])
        self.assertEqual(observed["F02"], ["P21"])
        self.assertEqual(observed["F03"], [])
        self.assertEqual(observed["F04"], ["P23"])


if __name__ == "__main__":
    unittest.main()
