"""Acceptance checks for the D trial drawings and comparison tables."""

import csv
import io
from itertools import pairwise
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from geometry import overlap, segment_hits
from r04 import PAPER_UNIT, load_plan, read_data
from r04_d import comparison_outputs, opening_length, trial_plan
from r04_d_equipment import outputs as equipment_outputs


def read_rows(content):
    return list(csv.DictReader(io.StringIO(content.lstrip("\ufeff"))))


def labels(content):
    return {node.text for node in ElementTree.fromstring(content).iter("{http://www.w3.org/2000/svg}text")}


class SchemeDDeliverablesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_plan()
        cls.data = read_data("r04-d")
        cls.outputs, cls.preferred, cls.fallback = comparison_outputs(cls.base, cls.data)

    def test_c_and_d_use_the_same_drawing_scale(self):
        names = [f"drawings/r04-{trial['id'].lower()}-comparison.svg" for trial in self.data["variants"]]
        sheets = [ElementTree.fromstring(self.outputs[name]) for name in names]
        self.assertEqual(len({sheet.attrib["viewBox"] for sheet in sheets}), 1)
        for sheet in sheets:
            self.assertEqual((sheet.attrib["width"], sheet.attrib["height"]), ("420mm", "297mm"))

    def test_openings_match_the_detail_and_comparison_table(self):
        rows = read_rows(self.outputs["tables/r04-d-comparison.csv"])
        self.assertEqual(
            [[opening["wall_id"] for opening in trial["openings"]] for trial in self.data["variants"]],
            [[], ["W32"], ["W32", "W43"]],
        )
        for trial in self.data["variants"][1:]:
            plan = trial_plan(self.base, self.data, trial)
            detail = labels(self.outputs[f"drawings/r04-{trial['id'].lower()}-detail.svg"])
            for opening in trial["openings"]:
                with self.subTest(trial=trial["id"], wall=opening["wall_id"]):
                    width = opening_length(plan, opening)
                    self.assertIn(f"{opening['wall_id']} ≈{width}", detail)
                    row = next(row for row in rows if row["试排"] == trial["label"]
                               and row["编号"] == opening["wall_id"])
                    self.assertEqual(int(row["图面估算"]), width)
                    self.assertFalse(any(overlap(wall["box"], opening["box"]) for wall in plan.walls
                                         if wall["id"] == opening["wall_id"]))
        self.assertTrue(all(not row["现场实测"] for row in rows))

    def test_equipment_ids_and_footprints_match_both_d_trials(self):
        rows = read_rows(self.outputs["tables/r04-d-dimensions.csv"])
        for name, plan in (("W37 首选柜", self.preferred), ("南侧备选柜", self.fallback)):
            for item in plan.scheme["equipment"]:
                identifier = item["id"]
                with self.subTest(layout=name, equipment=identifier):
                    row = next(row for row in rows if row["试排"] == name and row["编号"] == identifier)
                    self.assertEqual(row["校准占位 X × Y × 东西宽 × 南北深（mm）"],
                                     " × ".join(str(round(n * PAPER_UNIT)) for n in plan.box(item["box"])))
        d_sheet = labels(self.outputs["drawings/r04-d-single-comparison.svg"])
        for identifier in ("A02", "A04", "A05"):
            self.assertIn(identifier, d_sheet)
        base_oven, preferred_oven, fallback_oven = (
            next(item for item in plan.scheme["equipment"] if item["id"] == "A02")
            for plan in (self.base, self.preferred, self.fallback)
        )
        self.assertEqual(base_oven["stacked_on"], "A03")
        self.assertNotEqual(preferred_oven["box"], fallback_oven["box"])
        self.assertEqual(preferred_oven["room"], "living")
        self.assertEqual(fallback_oven["room"], "living")

    def test_equipment_drawings_use_the_calibrated_cabinets_and_appliance_ids(self):
        outputs = equipment_outputs(self.data, self.preferred, self.fallback)
        for content in outputs.values():
            ElementTree.fromstring(content)
        west_labels = " ".join(text for text in labels(outputs["drawings/r04-d-west-kitchen.svg"]) if text)
        for identifier in ("A02", "A04", "A05"):
            self.assertIn(identifier, west_labels)
        for plan in (self.preferred, self.fallback):
            counters = {item["id"]: item for item in plan.scheme["counters"]}
            equipment = {item["id"]: item for item in plan.scheme["equipment"]}
            cabinet = counters["D-OVEN-CABINET"]
            self.assertEqual(cabinet["box"], equipment["A02"]["box"])
            self.assertEqual(cabinet["size_mm"], [600, 600])
            for dimension in plan.box(cabinet["box"])[2:]:
                self.assertAlmostEqual(dimension * PAPER_UNIT, 600, delta=2)
            self.assertEqual(counters["C-WK-COUNTER"]["size_mm"], [2100, 600])

    def test_drawn_square_template_routes_account_for_operation_envelopes(self):
        single, double = self.data["variants"][1:]
        fallback_routes = self.data["d_layout"]["fallback"]["route_trials"]
        cases = (
            (self.preferred, single["route_trials"]),
            (trial_plan(self.base, self.data, double), double["route_trials"]),
            (self.fallback, fallback_routes),
        )
        for plan, routes in cases:
            obstacles = [plan.box(item["box"])
                         for section in ("walls", "furniture", "equipment", "operation_envelopes", "equipment_openings")
                         for item in plan.scheme[section]
                         if item.get("status") != "remove" and not item.get("stacked_on")]
            for route in routes:
                if not route.get("target_mm") or route.get("min_clear_mm") is None:
                    continue
                with self.subTest(route=route["id"]):
                    points = list(map(plan.point, route["points"]))
                    clear_width = max(route["target_mm"], route["min_clear_mm"])
                    half_side = clear_width / (2 * PAPER_UNIT)
                    fits = not any(segment_hits(box, start, end, half_side)
                                   for start, end in pairwise(points) for box in obstacles)
                    self.assertEqual(fits, route["min_clear_mm"] >= route["target_mm"])

    def test_w43_trial_extent_matches_the_south_route_template(self):
        double = self.data["variants"][2]
        opening = next(item for item in double["openings"] if item["wall_id"] == "W43")
        route = next(item for item in double["route_trials"] if item["id"] == "D-D-SOUTH")
        west_edge = self.base.x(opening["box"][0])
        center = self.base.x(route["template_at"][0])
        extent = (center - west_edge) * PAPER_UNIT + route["target_mm"] / 2
        self.assertEqual(round(extent / 5) * 5, double["decision"]["w43_drawn_route_mm"])


if __name__ == "__main__":
    unittest.main()
