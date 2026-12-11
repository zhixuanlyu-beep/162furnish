"""Acceptance checks for the selected H layout and its published drawings."""

import csv
import io
import sys
import unittest
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from geometry import covered_by_floor, inside_sector, overlap, rect_bounds, route_crosses_threshold, segment_hits
from r04 import PAPER_UNIT, Plan, load_plan, read_data
from r04_fgh import BOOKLET, DIMENSIONS, WEST_LIVING_DRAWING, outputs
from r04_fgh_layout import apply_common_layout
from r04_fgh_walk import square_walk, widest_walk


class EastKitchenSeriesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_plan()
        cls.variants = [read_data("r04-h")]
        cls.updated = [apply_common_layout(Plan(cls.base.source, variant), variant)
                       for variant in cls.variants]
        cls.generated = outputs(cls.base.source, cls.variants[0])
        cls.dimensions = list(csv.DictReader(io.StringIO(cls.generated[DIMENSIONS].lstrip("\ufeff"))))

    def test_fixed_openings_and_comparable_equipment(self):
        source_openings = {door["id"]: door["span"] for door in self.base.doors}
        for variant in self.variants:
            with self.subTest(variant=variant["id"]):
                openings = {record["id"]: record for record in variant["opening_refs"]}
                for identifier in ("D06", "E01", "E02", "D08"):
                    self.assertEqual(openings[identifier]["span"], source_openings[identifier])
                self.assertEqual(next(item["span"] for item in variant["doors"] if item["id"] == "D03"),
                                 source_openings["D03"])
                self.assertEqual(openings["D06"]["span_mm"], 735)
                self.assertEqual(openings["D08"]["clear_mm"], 625)
                equipment = {record["id"]: record for record in variant["equipment"]}
                self.assertEqual(equipment["A03"]["room"], "balcony-c")
                self.assertEqual(equipment["A01"]["room"], "kitchen-b")
                self.assertEqual(equipment["A02"]["room"], "kitchen-b")
                self.assertNotIn("stacked_on", equipment["A02"])
                self.assertEqual(equipment["A06"]["stacked_on"], "A03")
                self.assertEqual(equipment["A06"]["box"], equipment["A03"]["box"])
                points = {point["id"] for point in variant["service_points"]}
                self.assertTrue(all(set(item["service_point_ids"]) <= points for item in equipment.values()))
                dining_tables = [item for item in self.updated[0]["furniture"] if item.get("size_mm") == [700, 1190]]
                self.assertEqual([item["room"] for item in dining_tables], ["east-public"])
                options = variant["laundry"]["placements"]
                self.assertEqual({option["room"] for option in options}, {"bath-b"})
                for option in options:
                    expected = [720, 600]
                    self.assertEqual(option["size_mm"], expected[::-1])
                    for measured, nominal in zip(self.base.box(option["box"])[2:], expected):
                        self.assertAlmostEqual(measured * PAPER_UNIT, nominal, delta=2)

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
                for identifier in ("C-SIDEBOARD", "M01", "M02", "W01", "W02"):
                    self.assertEqual(furniture[identifier]["box"], old_furniture[identifier]["box"])
                dining = variant["dining_trial"]
                self.assertEqual(dining["table_box"], furniture["F-TABLE"]["box"])
                self.assertEqual(dining["table_box"][1], old_furniture["F-TABLE"]["box"][1])
                self.assertAlmostEqual(dining["west_edge_mm"], 1350, delta=2)
                self.assertAlmostEqual(dining["west_clearance_mm"], 450, delta=25)
                self.assertAlmostEqual(dining["east_clearance_mm"], 970, delta=3)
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
                primary = variant["laundry_trials"]["primary"]
                fallback = variant["laundry_trials"]["fallback"]
                self.assertEqual((primary["room"], primary["front"]), ("bath-b", "west"))
                self.assertIsNone(fallback)
                self.assertEqual(variant["bookcase"]["reading_location"], "multifunction-northwest")
                self.assertEqual(variant["bookcase"]["bookcase_clearance_mm"], 450)

    def test_main_walk_results_are_published_for_two_states_at_selected_position(self):
        for variant in self.updated:
            with self.subTest(variant=variant["id"]):
                walks = variant["fridge_trial"]["walks"]
                self.assertEqual(len({walk["id"] for walk in walks}), 2)
                self.assertEqual({walk["state"] for walk in walks}, {"open", "closed"})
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
                        d08 = next(door for door in variant["doors"] if door["id"] == "D08")
                        self.assertFalse(inside_sector(candidate[key], d08), key)

                fixed = [*(wall for wall in variant["walls"] if wall.get("status") != "remove"),
                         *equipment, *pulls,
                         *(item for item in furniture.values() if not item["id"].startswith("F-CHAIR-"))]
                for route in variant["routes"]:
                    if route["kind"] not in {"alternate", "appliance-transport"}:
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
                for text in ("A04", "D09", "E01", "D05", "办公", "留宿", "西客厅", "D04"):
                    self.assertIn(text, details_text)
                self.assertTrue(any(row["编号"] == "A04" for row in schedule))
                laundry_ids = ("B01", "D11", "D09", "E01", "D08")
                for identifier in laundry_ids:
                    self.assertIn(identifier, laundry_text)
                    self.assertTrue(any(identifier in row["编号"] or identifier in row["类别"]
                                        for row in schedule), identifier)
                self.assertIn(f'{prefix.removeprefix("drawings/")}-full.svg', self.generated[BOOKLET])
                self.assertIn(f'{prefix.removeprefix("drawings/")}-details.svg', self.generated[BOOKLET])
                self.assertIn(f"R04-{letter}复尺记录.html", self.generated[BOOKLET])

    def test_h_publications_agree_on_washer_and_dining_trial(self):
        h = self.updated[0]
        self.assertEqual(next(room["name"] for room in h["rooms"] if room["id"] == "east-public"), "餐厅")
        self.assertEqual([walk["model_clear_mm"] for walk in h["fridge_trial"]["walks"]
                          if walk["candidate"] == "primary"], [950, 950])
        washer = h["laundry_trials"]["primary"]
        self.assertEqual(washer["opening_ids"], ["D11", "D09", "E01", "D08"])
        self.assertIsNone(washer["available"])
        for new_edge, old_edge in zip(rect_bounds(washer["box"])[2:], (484.518519, 256.603499)):
            self.assertAlmostEqual(new_edge, old_edge, places=3)
        transport = next(route for route in h["routes"] if route["id"] == "B01-IN")
        serving = next(route for route in h["routes"] if route["id"] == "SERVING")
        self.assertIsNone(transport["fits"])
        fixed = [*(wall for wall in h["walls"] if wall.get("status") != "remove"),
                 *h["fixtures"], *h["equipment"],
                 *(item for item in h["furniture"] if not item["id"].startswith("F-CHAIR-"))]
        self.assertFalse([item["id"] for item in fixed if any(
            segment_hits(item["box"], start, end) for start, end in pairwise(transport["points"])
        )])
        for route, openings in ((transport, washer["opening_ids"]), (serving, ("D06", "E02", "E01"))):
            for identifier in openings:
                door = next(door for door in h["doors"] if door["id"] == identifier)
                (x1, y1), (x2, y2) = door["span"]
                threshold = [min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)]
                self.assertTrue(route_crosses_threshold(route["points"], door | {"threshold": threshold}), identifier)
        schedule = [row for row in self.dimensions if row["方案"] == "H"]
        row = next(row for row in schedule if row["编号"] == washer["id"])
        self.assertEqual(row["标称或目标"], "600 × 720 mm")
        self.assertIn("机门朝西", row["图面估算"])
        self.assertIn("待", row["状态"])
        self.assertEqual(row["现场实测"], "")
        docs = ("drawings/r04-h-laundry.svg", "docs/R04-H复尺记录.html", BOOKLET)
        for filename in docs:
            with self.subTest(output=filename):
                self.assertIn("600 × 720 mm", self.generated[filename])
                self.assertIn("D11 → D09 → E01 → D08", self.generated[filename])

    def test_only_h_is_published(self):
        self.assertEqual(set(self.generated), {
            BOOKLET, DIMENSIONS, WEST_LIVING_DRAWING, "docs/R04-H复尺记录.html",
            *(f"drawings/r04-h-{name}.svg" for name in ("full", "kitchen", "details", "laundry", "study")),
        })
        self.assertEqual({row["方案"] for row in self.dimensions}, {"H"})
        self.assertNotIn("方案比较", self.generated[BOOKLET])
        self.assertNotIn("r04-f-", self.generated[BOOKLET])
        self.assertNotIn("r04-g-", self.generated[BOOKLET])

    def test_west_living_furniture_preserves_sizes_and_uses_approved_offsets(self):
        h = self.updated[0]
        floor = next(room["floor"] for room in h["rooms"] if room["id"] == "living")
        furniture = {item["id"]: item for item in h["furniture"]}

        def mm_box(box):
            return tuple(value * PAPER_UNIT for value in self.base.box(box))

        west, north, _, depth = mm_box(floor[0])
        for identifier, expected_size in (("L01", (2631, 843)), ("L03", (1012, 387)),
                                          ("L04", (1817, 275)), ("C-SIDEBOARD", (1200, 400)),
                                          ("F-SOUTH-LOW", (900, 400))):
            item = furniture[identifier]
            self.assertTrue(covered_by_floor(item["box"], floor), identifier)
            for actual, expected in zip(mm_box(item["box"])[2:], expected_size):
                self.assertAlmostEqual(actual, expected, delta=2, msg=identifier)

        sofa, table, tv = (mm_box(furniture[identifier]["box"]) for identifier in ("L01", "L03", "L04"))
        self.assertAlmostEqual(sofa[0] - west, 1000, delta=1)
        self.assertAlmostEqual(sofa[1] - north, 950, delta=1)
        self.assertAlmostEqual(table[1] - sofa[1] - sofa[3], 400, delta=1)
        self.assertAlmostEqual(north + depth - tv[1] - tv[3], 25, delta=1)
        for item in (table, tv):
            self.assertAlmostEqual(item[0] + item[2] / 2, sofa[0] + sofa[2] / 2, delta=1)
        self.assertEqual(furniture["L01"]["front"], "south")

        living = h["west_living"]
        conditions = {condition["id"]: condition for condition in living["conditions"]}
        storage = conditions["storage-access"]["envelopes"]
        self.assertEqual({item["furniture"] for item in storage}, {"C-SIDEBOARD", "F-SOUTH-LOW"})
        for item in storage:
            x, y, width, depth = mm_box(item["box"])
            cabinet_x, cabinet_y, cabinet_width, _ = mm_box(furniture[item["furniture"]]["box"])
            self.assertTrue(covered_by_floor(item["box"], floor))
            self.assertAlmostEqual(x, cabinet_x)
            self.assertAlmostEqual(width, cabinet_width)
            self.assertAlmostEqual(y + depth, cabinet_y)
            self.assertAlmostEqual(depth, 450)
        tv_service = conditions["tv-service"]
        shifted, = tv_service["furniture_overrides"]
        service, = tv_service["envelopes"]
        shifted_y, shifted_depth = mm_box(shifted["box"])[1::2]
        service_y, service_depth = mm_box(service["box"])[1::2]
        self.assertAlmostEqual(table[1] - shifted_y, 200)
        self.assertAlmostEqual(shifted_y + shifted_depth, service_y)
        self.assertAlmostEqual(service_y + service_depth, tv[1])
        self.assertAlmostEqual(service_depth, living["service_available_mm"], delta=1)

        delivery = living["delivery"]
        self.assertEqual(delivery["opening_ids"], ["D11", "D10"])
        self.assertIsNone(delivery["fits"])
        for identifier in delivery["opening_ids"]:
            door = next(door for door in h["doors"] if door["id"] == identifier)
            (x1, y1), (x2, y2) = door["span"]
            threshold = [min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)]
            self.assertTrue(route_crosses_threshold(delivery["points"], door | {"threshold": threshold}))

        drawing = ElementTree.fromstring(self.generated[WEST_LIVING_DRAWING])
        self.assertEqual((drawing.get("width"), drawing.get("height")), ("420mm", "297mm"))
        drawing_text = " ".join(drawing.itertext())
        for token in ("L01", "L03", "L04", "D01", "D02", "D03", "D04", "D10", "D12", "841"):
            self.assertIn(token, drawing_text)
        self.assertIn(WEST_LIVING_DRAWING, self.generated[BOOKLET])

    def test_west_living_branch_results_cover_each_condition_and_publish_separate_field_values(self):
        h = self.updated[0]
        walks = h["west_living"]["walks"]
        doors = {item["id"]: item for item in h["doors"]}
        targets = {"D01": 900, "D02": 900, "D03": 900, "D04": 900, "D12": 800}
        conditions = {walk["condition"] for walk in walks}
        self.assertEqual(conditions, {"normal", "storage-access", "tv-service"})
        self.assertEqual(len(walks), 15)
        self.assertEqual({(walk["condition"], walk["door_id"]) for walk in walks},
                         {(condition, door) for condition in conditions for door in targets})
        schedule = {row["编号"]: row for row in self.dimensions}
        for identifier, estimate in (("D10", 600), ("D12", 750)):
            self.assertEqual(doors[identifier]["clear_mm"], estimate)
            self.assertIn(f"净口估算 {estimate} mm", schedule[identifier]["图面估算"])
            self.assertEqual(schedule[identifier]["现场实测"], "")

        sofa = next(item for item in h["furniture"] if item["id"] == "L01")["box"]
        sofa_middle = sofa[0] + sofa[2] / 2
        start_edge = doors["D10"]["hinge"][0] - doors["D10"]["radius"]
        for walk in walks:
            identifier = walk["door_id"]
            target = targets[identifier]
            width = walk["model_clear_mm"]
            with self.subTest(condition=walk["condition"], door=identifier):
                self.assertEqual(walk["target_mm"], target)
                self.assertEqual(walk["fits"], width >= target)
                self.assertTrue(walk["points"])
                self.assertLess(walk["points"][0][0], start_edge)
                if identifier in {"D01", "D04"}:
                    crossings = [(first, last) for first, last in pairwise(walk["points"])
                                 if min(first[0], last[0]) < sofa_middle < max(first[0], last[0])]
                    self.assertTrue(crossings)
                    self.assertTrue(all(max(first[1], last[1]) < sofa[1] for first, last in crossings))
                if identifier == "D12":
                    self.assertAlmostEqual(width, 841, delta=2)
                row = schedule[walk["id"]]
                self.assertEqual(row["标称或目标"], f"{target} × {target} mm")
                self.assertIn(f"{width} mm", row["图面估算"])
                self.assertEqual(row["现场实测"], "")
                self.assertIn(walk["label"], self.generated[BOOKLET])
                self.assertIn(f'图面估算 {width} mm', self.generated["docs/R04-H复尺记录.html"])

    def test_study_and_dining_fit_calibrated_rooms(self):
        h = self.updated[0]

        def millimetre_box(box):
            return tuple(dimension * PAPER_UNIT for dimension in self.base.box(box))

        rooms = {room["id"]: room for room in h["rooms"]}
        furniture = {item["id"]: item for item in h["furniture"]}
        operations = {item["furniture"]: item["box"] for item in h["operation_envelopes"]}
        study_floor = rooms["kitchen-a"]["floor"]
        west, north, width, depth = millimetre_box(study_floor[0])
        self.assertIn("书房", rooms["kitchen-a"]["name"])
        self.assertTrue("F-WEST-STORAGE" not in furniture or furniture["F-WEST-STORAGE"].get("omit"))
        bookcase = furniture["C-bookcase"]
        self.assertEqual(bookcase["room"], "kitchen-a")
        x, y, _, _ = millimetre_box(bookcase["box"])
        self.assertAlmostEqual(x, west)
        self.assertAlmostEqual(y - north, 1650)
        self.assertTrue(covered_by_floor(operations["C-bookcase"], study_floor))
        study = h["study_trial"]
        single = study["single"]["desks"][0]
        self.assertEqual(furniture[single["id"]]["box"], single["box"])
        x, y, depth_x, depth_y = millimetre_box(single["box"])
        self.assertAlmostEqual((x - west) * 2 + depth_x, width)
        for measured, expected in ((y - north, 100), (depth_x, 1200), (depth_y, 600)):
            self.assertAlmostEqual(measured, expected)
        dual_desks = study["dual"]["desks"]
        self.assertEqual(len(dual_desks), 2)
        for desk, setback in zip(dual_desks, (650, 1900)):
            self.assertNotIn(desk["id"], furniture)
            self.assertTrue(covered_by_floor(desk["box"], study_floor))
            x, y, depth_x, depth_y = millimetre_box(desk["box"])
            for measured, expected in ((x + depth_x, west + width), (y - north, setback),
                                       (depth_x, 550), (depth_y, 1100)):
                self.assertAlmostEqual(measured, expected)
        self.assertEqual((study["occupied_clear_mm"], study["tucked_clear_mm"], study["entrance_target_mm"]),
                         (320, 670, 650))
        target = study["entrance_target_mm"]
        half = target / 2
        d03 = next(item for item in h["doors"] if item["id"] == "D03")
        entry_mid = sum(self.base.x(point[0]) * PAPER_UNIT for point in d03["span"]) / 2
        start = (entry_mid, north + depth - half, 0, 0)
        goal = (west + half, north + 1750, width - target, 50)
        desk_boxes = [millimetre_box(item["box"]) for item in dual_desks]
        for state, fits in (("chair_boxes", False), ("tucked_chair_boxes", True)):
            obstacles = desk_boxes + [millimetre_box(box) for box in study["dual"][state]]
            self.assertEqual(bool(square_walk(millimetre_box(study_floor[0]), obstacles, start, goal, target)), fits)
        dining_west, dining_north, _, _ = millimetre_box(rooms["east-public"]["floor"][0])
        x, y, depth_x, depth_y = millimetre_box(furniture["H-DINING-SIDEBOARD"]["box"])
        for measured, expected in ((x, dining_west), (y - dining_north, 300), (depth_x, 350), (depth_y, 1200)):
            self.assertAlmostEqual(measured, expected)
        sideboard_use = operations["H-DINING-SIDEBOARD"]
        self.assertAlmostEqual(millimetre_box(sideboard_use)[2], 450)
        self.assertTrue(all(not overlap(sideboard_use, pull["box"]) for pull in h["dining_trial"]["chair_pulls"]))
        for item in (item for item in h["furniture"] + h["equipment"] if not item.get("omit")):
            self.assertFalse(any(overlap(item["box"], floor) for floor in rooms["passage"]["floor"]), item["id"])

        study_svg = ElementTree.fromstring(self.generated["drawings/r04-h-study.svg"])
        self.assertEqual((study_svg.get("width"), study_svg.get("height")), ("420mm", "297mm"))
        for token in ("D03", "X4", "320", "670", "650"):
            self.assertIn(token, " ".join(study_svg.itertext()))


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
