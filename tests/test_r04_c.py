"""Regressions for the Scheme C drawing and selection schedule data contract."""

import csv
import io
from itertools import combinations
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from geometry import covered_by_floor, inside_sector, overlap
from r04 import PAPER_UNIT, booklet, load_plan
from r04_equipment import outputs as equipment_outputs
from r04_measured import outputs as measured_outputs
from r04_schedule import outputs as schedule_outputs


def drawing_labels(svg):
    root = ElementTree.fromstring(svg)
    return {node.text for node in root.iter("{http://www.w3.org/2000/svg}text")}


class SchemeCDeliverablesTest(unittest.TestCase):
    def test_corrected_plan_has_no_u1_u2_obstruction_or_template_through_d09(self):
        plan = load_plan()
        self.assertEqual(plan.features, [])
        self.assertIn("W49", {wall["id"] for wall in plan.walls})

        route = next(item for item in plan.scheme["routes"] if item.get("template_at"))
        d09 = next(item for item in plan.doors if item["id"] == "D09")
        self.assertEqual(route["template_at"], [417, 225])
        self.assertLess(route["template_at"][1], min(point[1] for point in d09["span"]))
        self.assertEqual(route["points"], [[417, 225], [417, 185.5], [450, 185.5]])

        contents = [
            *measured_outputs(plan).values(),
            *equipment_outputs(plan).values(),
            *schedule_outputs(plan).values(),
            booklet(plan),
        ]
        for content in contents:
            self.assertNotIn("U1", content)
            self.assertNotIn("U2", content)

    def test_equipment_ids_resolve_in_both_drawings_and_schedule(self):
        plan = load_plan()
        equipment_ids = {item["id"] for item in plan.scheme["equipment"]}
        self.assertGreaterEqual(equipment_ids, {"A01", "A02", "A03", "A04", "A05", "A06", "B01"})

        a3 = measured_outputs(plan)["drawings/r04-c-a3-measured.svg"]
        self.assertTrue(equipment_ids.issubset(drawing_labels(a3)))

        equipment = equipment_outputs(plan)["drawings/r04-c-equipment.svg"]
        equipment_text = " ".join(sorted(text for text in drawing_labels(equipment) if text))
        for identifier in equipment_ids:
            with self.subTest(identifier=identifier):
                self.assertIn(identifier, equipment_text)

        table = schedule_outputs(plan)["tables/r04-c-dimensions.csv"]
        rows = list(csv.DictReader(io.StringIO(table.lstrip("\ufeff"))))
        scheduled = [row["编号"] for row in rows if row["编号"] in equipment_ids]
        self.assertCountEqual(equipment_ids, scheduled)

    def test_trial_footprints_fit_the_rooms_without_overlap(self):
        plan = load_plan()
        floors = {room["id"]: room["floor"] for room in plan.rooms}
        equipment = [item for item in plan.scheme["equipment"] if not item.get("stacked_on")]
        items = plan.furniture + equipment
        self.assertEqual(len(items), len({item["id"] for item in items}))
        swinging = [door for door in plan.doors if door["kind"] == "swing"]
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertTrue(covered_by_floor(item["box"], floors[item["room"]]))
                self.assertFalse(any(inside_sector(item["box"], door) for door in swinging))
        for first, second in combinations(items, 2):
            with self.subTest(first=first["id"], second=second["id"]):
                self.assertFalse(overlap(first["box"], second["box"]))

    def test_kitchen_bays_preserve_dishwasher_width_and_oven_location(self):
        plan = load_plan()
        equipment = {item["id"]: item for item in plan.scheme["equipment"]}
        first, second, third = [equipment[identifier]["box"] for identifier in ("A01", "A05", "A03")]
        self.assertLess(first[1], second[1])
        self.assertLess(second[1], third[1])
        self.assertAlmostEqual(plan.box(second)[3] * PAPER_UNIT, 600, delta=2)
        self.assertEqual(equipment["A02"]["stacked_on"], "A03")
        self.assertEqual(equipment["A06"]["stacked_on"], "A03")


if __name__ == "__main__":
    unittest.main()
