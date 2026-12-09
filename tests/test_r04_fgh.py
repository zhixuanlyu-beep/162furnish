"""Acceptance checks for the F/G/H trial layouts and their published IDs."""

import csv
import io
import sys
import unittest
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from geometry import covered_by_floor, inside_sector, overlap, segment_hits
from r04 import PAPER_UNIT, load_plan, read_data
from r04_fgh import BOOKLET, DIMENSIONS, outputs


class EastKitchenSeriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_plan()
        cls.variants = [read_data(f"r04-{letter}") for letter in "fgh"]
        cls.generated = outputs(cls.base.source, cls.variants)
        cls.dimensions = list(csv.DictReader(io.StringIO(cls.generated[DIMENSIONS].lstrip("\ufeff"))))

    def test_fixed_openings_and_comparable_equipment(self):
        source_openings = {door["id"]: door["span"] for door in self.base.doors}
        shared_sizes = {record["id"]: record["size_mm"] for record in self.variants[0]["equipment"]}
        for variant in self.variants:
            with self.subTest(variant=variant["id"]):
                openings = {record["id"]: record for record in variant["opening_refs"]}
                for identifier in ("D06", "E01", "E02", "D08"):
                    self.assertEqual(openings[identifier]["span"], source_openings[identifier])
                self.assertEqual(openings["D06"]["span_mm"], 735)
                self.assertEqual(openings["D08"]["clear_mm"], 625)
                equipment = {record["id"]: record for record in variant["equipment"]}
                self.assertEqual({key: record["size_mm"] for key, record in equipment.items()}, shared_sizes)
                self.assertEqual(equipment["A03"]["room"], "balcony-c" if variant["id"] == "H" else "kitchen-b")
                self.assertEqual(equipment["A01"]["room"], "balcony-c" if variant["id"] == "G" else "kitchen-b")
                self.assertEqual(equipment["A02"]["room"], "kitchen-b")
                self.assertNotIn("stacked_on", equipment["A02"])
                self.assertEqual(equipment["A06"]["stacked_on"], "A03")
                self.assertEqual(equipment["A06"]["box"], equipment["A03"]["box"])
                points = {point["id"] for point in variant["service_points"]}
                self.assertTrue(all(set(item["service_point_ids"]) <= points for item in equipment.values()))
                dining_tables = [item for item in variant["furniture"] if item.get("size_mm") == [750, 1190]]
                self.assertEqual([item["room"] for item in dining_tables], ["east-public"])
                options = variant["laundry"]["placements"]
                self.assertEqual({option["room"] for option in options}, {"bath-a", "bath-b", "balcony-a"})
                for option in options:
                    for measured in self.base.box(option["box"])[2:]:
                        self.assertAlmostEqual(measured * PAPER_UNIT, 650, delta=2)

    def test_trial_footprints_and_closed_equipment_routes(self):
        for variant in self.variants:
            with self.subTest(variant=variant["id"]):
                rooms = {room["id"]: room["floor"] for room in variant["rooms"]}
                equipment = [item for item in variant["equipment"] if item["id"] in
                             {"A01", "A02", "A03", "A04", "A05", "A06"}]
                for item in equipment:
                    self.assertTrue(covered_by_floor(item["box"], rooms[item["room"]]), item["id"])
                    for physical, nominal in zip(self.base.box(item["box"])[2:], item["size_mm"]):
                        self.assertAlmostEqual(physical * PAPER_UNIT, nominal, delta=2, msg=item["id"])
                e02 = next(door for door in variant["doors"] if door["id"] == "E02")
                for item in equipment:
                    self.assertFalse(inside_sector(item["box"], e02), item["id"])
                swing_conflicts = [opening for opening in variant["equipment_openings"]
                                   if inside_sector(opening["box"], e02)]
                self.assertEqual([opening["equipment_id"] for opening in swing_conflicts], ["A02"])
                self.assertIn("冲突", swing_conflicts[0]["status"])

                furniture = {item["id"]: item for item in variant["furniture"]}
                pulls = [item for item in variant["operation_envelopes"]
                         if item["furniture"].startswith("F-CHAIR-")]
                self.assertEqual(len(pulls), 4)
                for pull in pulls:
                    original = furniture[pull["furniture"]]["box"][0]
                    delta = abs(self.base.x(pull["box"][0]) - self.base.x(original)) * PAPER_UNIT
                    self.assertAlmostEqual(delta, 450, delta=1)
                    self.assertTrue(covered_by_floor(pull["box"], rooms["east-public"]), pull["id"])
                for candidate in variant["laundry"]["placements"]:
                    for key in ("box", "door_box", "maintenance_box"):
                        self.assertTrue(covered_by_floor(candidate[key], rooms[candidate["room"]]), candidate["id"])
                        self.assertFalse(any(overlap(candidate[key], fixture["box"])
                                             for fixture in variant["fixtures"]), candidate["id"])

                fixed = [*variant["walls"], *equipment, *pulls,
                         *(item for item in furniture.values() if not item["id"].startswith("F-CHAIR-"))]
                for route in variant["routes"]:
                    if route["kind"] != "alternate":
                        hits = [item["id"] for item in fixed
                                if any(segment_hits(item["box"], start, end)
                                       for start, end in pairwise(route["points"]))]
                        self.assertFalse(hits, (route["id"], hits))

    def test_svg_ids_match_dimension_schedule(self):
        for variant in self.variants:
            letter = variant["id"]
            prefix = f"drawings/r04-{letter.lower()}"
            with self.subTest(variant=letter):
                full = ElementTree.fromstring(self.generated[f"{prefix}-full.svg"])
                self.assertEqual((full.get("width"), full.get("height")), ("420mm", "297mm"))
                view_width = float(full.get("viewBox").split()[2])
                self.assertAlmostEqual(420 / view_width, PAPER_UNIT / 50)
                kitchen = ElementTree.fromstring(self.generated[f"{prefix}-kitchen.svg"])
                laundry = ElementTree.fromstring(self.generated[f"{prefix}-laundry.svg"])
                kitchen_text = " ".join(kitchen.itertext())
                laundry_text = " ".join(laundry.itertext())
                schedule = [row for row in self.dimensions if row["方案"] == letter]
                self.assertTrue(all(row["现场实测"] == "" for row in schedule))
                for identifier in ("A01", "A02", "A03", "A04", "A05", "A06", "D06", "E02"):
                    self.assertIn(identifier, kitchen_text)
                    self.assertTrue(any(row["编号"] == identifier for row in schedule), identifier)
                for identifier in ("B01", "D08", "D12", "D04"):
                    self.assertIn(identifier, laundry_text)
                    self.assertTrue(any(identifier in row["编号"] or identifier in row["类别"]
                                        for row in schedule), identifier)
                self.assertIn(f'{prefix.removeprefix("drawings/")}-full.svg', self.generated[BOOKLET])
                self.assertIn(f"R04-{letter}复尺记录.html", self.generated[BOOKLET])


if __name__ == "__main__":
    unittest.main()
