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
from r04 import PAPER_UNIT, Plan, load_plan, read_data
from r04_fgh import BOOKLET, DIMENSIONS, outputs
from r04_fgh_layout import apply_common_layout
from r04_fgh_walk import main_corridor, square_walk, widest_walk


class EastKitchenSeriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_plan()
        cls.variants = [read_data(f"r04-{letter}") for letter in "fgh"]
        cls.updated = [apply_common_layout(Plan(cls.base.source, variant), variant)
                       for variant in cls.variants]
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

    def test_shared_layout_moves_furniture_and_preserves_each_kitchen(self):
        for original, variant in zip(self.variants, self.updated):
            with self.subTest(variant=variant["id"]):
                for key in ("walls", "doors", "rooms", "windows", "counters"):
                    self.assertEqual(variant[key], original[key])
                kitchen_items = {"A01", "A02", "A03", "A05", "A06"}
                self.assertEqual([item for item in variant["equipment"] if item["id"] in kitchen_items],
                                 [item for item in original["equipment"] if item["id"] in kitchen_items])
                old_furniture = {item["id"]: item for item in original["furniture"]}
                furniture = {item["id"]: item for item in variant["furniture"]}
                for identifier in ("C-SIDEBOARD", "C-bookcase", "M01", "M02", "W01", "W02"):
                    self.assertEqual(furniture[identifier]["box"], old_furniture[identifier]["box"])
                dining = variant["dining_trial"]
                self.assertEqual(dining["table_box"], furniture["F-TABLE"]["box"])
                self.assertEqual(dining["table_box"][1], old_furniture["F-TABLE"]["box"][1])
                self.assertAlmostEqual(dining["west_edge_mm"], 1350, delta=2)
                self.assertAlmostEqual(dining["west_clearance_mm"], 450, delta=25)
                self.assertAlmostEqual(dining["east_clearance_mm"], 900, delta=35)
                for pull in dining["chair_pulls"]:
                    chair = furniture[pull["furniture"]]
                    travel = self.base.x(pull["box"][0]) - self.base.x(chair["box"][0])
                    self.assertAlmostEqual(abs(travel) * PAPER_UNIT, 450, delta=1)
                fridge = variant["fridge_trial"]
                east_room = next(room["floor"] for room in variant["rooms"] if room["id"] == "east-public")
                self.assertEqual((fridge["primary"]["front"], fridge["fallback"]["front"]), ("west", "east"))
                self.assertNotEqual(fridge["primary"]["box"], fridge["fallback"]["box"])
                for candidate in (fridge["primary"], fridge["fallback"]):
                    self.assertTrue(covered_by_floor(candidate["box"], east_room), candidate["id"])
                self.assertEqual(variant["laundry_trials"]["primary"]["room"], "balcony-a")
                self.assertEqual(variant["laundry_trials"]["primary"]["front"], "north")
                self.assertEqual(variant["laundry_trials"]["fallback"]["room"], "bath-a")

    def test_main_walk_results_are_published_for_two_states_at_all_three_positions(self):
        for original, variant in zip(self.variants, self.updated):
            with self.subTest(variant=variant["id"]):
                walks = variant["fridge_trial"]["walks"]
                self.assertEqual(len({walk["id"] for walk in walks}), 6)
                self.assertEqual(len(walks), 6)
                for walk in walks:
                    width = walk["model_clear_mm"]
                    self.assertEqual(walk["target_mm"], 900)
                    self.assertEqual(walk["fits"], width >= 900)
                    self.assertEqual(walk["shortfall_mm"], max(0, 900 - width))
                    if width:
                        self.assertLess(walk["points"][0][1], 259)
                        self.assertGreater(walk["points"][-1][0], 437)
                    self.assertIn(walk["label"], self.generated[BOOKLET])
                    row = next(row for row in self.dimensions if row["方案"] == variant["id"]
                               and row["编号"] == walk["id"])
                    self.assertEqual(row["标称或目标"], "900 × 900 mm")
                    if walk["candidate"] == "original":
                        baseline = main_corridor(self.base, original, variant["fridge_trial"]["original"],
                                                 opened=walk["state"] == "open")
                        self.assertEqual(width, baseline["model_clear_mm"])

    def test_original_trial_footprints_and_closed_equipment_routes(self):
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
                details = ElementTree.fromstring(self.generated[f"{prefix}-details.svg"])
                kitchen_text = " ".join(kitchen.itertext())
                laundry_text = " ".join(laundry.itertext())
                details_text = " ".join(details.itertext())
                schedule = [row for row in self.dimensions if row["方案"] == letter]
                self.assertTrue(all(row["现场实测"] == "" for row in schedule))
                door_rows = {row["编号"]: row for row in schedule if row["类别"] == "门窗与洞口"}
                self.assertIn("700 mm", door_rows["D09"]["图面估算"])
                self.assertIn("950 mm", door_rows["E01"]["图面估算"])
                self.assertIn("625 mm", door_rows["D08"]["图面估算"])
                self.assertEqual(door_rows["C门"]["标称或目标"], "800 mm")
                for identifier in ("A01", "A02", "A03", "A05", "A06", "D06", "E02"):
                    self.assertIn(identifier, kitchen_text)
                    self.assertTrue(any(row["编号"] == identifier for row in schedule), identifier)
                for text in ("A04", "D09", "E01", "D05", "办公", "留宿", "西家政", "D04"):
                    self.assertIn(text, details_text)
                self.assertTrue(any(row["编号"] == "A04" for row in schedule))
                for identifier in ("B01", "D08", "D12", "D04"):
                    self.assertIn(identifier, laundry_text)
                    self.assertTrue(any(identifier in row["编号"] or identifier in row["类别"]
                                        for row in schedule), identifier)
                self.assertIn(f'{prefix.removeprefix("drawings/")}-full.svg', self.generated[BOOKLET])
                self.assertIn(f'{prefix.removeprefix("drawings/")}-details.svg', self.generated[BOOKLET])
                self.assertIn(f"R04-{letter}复尺记录.html", self.generated[BOOKLET])


class ContinuousSquareTest(unittest.TestCase):
    def test_corner_capacity_uses_whole_square_along_the_walk(self):
        floor = (0, 0, 2000, 2000)
        obstacles = [("cabinet", (650, 0, 1000, 1110))]

        def endpoints(width):
            return (width / 2, 0, 0, 2000), (2000 - width / 2, 0, 0, 2000)

        width, path = widest_walk(floor, obstacles, endpoints, 1000)
        self.assertEqual(width, 890)
        self.assertTrue(path)
        self.assertFalse(square_walk(floor, [box for _, box in obstacles], *endpoints(900), 900))


if __name__ == "__main__":
    unittest.main()
