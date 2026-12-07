"""Regression cases for R03 option search and analysis guards."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit import route_blockers
from feasibility import portal_case, run_feasibility
from search import RowSearch


class SearchTests(unittest.TestCase):
    def test_interval_search_finds_a_bent_continuous_path(self):
        inputs = (
            [(0,0,5,3),(2,2,3,8),(2,8,6,2)],
            [("cabinet",(3.8,1.8,1,5))],
            [],
        )
        search = RowSearch((0,0,8,10),(1,1.5),(7,9),inputs,2,0.25)
        path = search.path(1.2)
        self.assertIsNotNone(path)
        self.assertEqual(route_blockers({"points":path},1.2,*inputs),[])
        self.assertGreater(len(path),3)

    def test_search_cannot_jump_a_gap_between_sample_rows(self):
        inputs = ([(0,0,4,2),(0,2.05,4,4)],[],[])
        search = RowSearch((0,0,4,6),(2,1),(2,4.5),inputs,1,0.5)
        self.assertIsNone(search.path(0.2))

    def test_search_cannot_skip_a_thin_barrier_between_candidate_columns(self):
        inputs = ([(0,0,5,4)],[("sliver",(2.03,0,0.03,4))],[])
        search = RowSearch((0,0,5,4),(1,2),(4,2),inputs,1,0.5)
        self.assertIsNone(search.path(0.2))


class R03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout,cls.audit,cls.config=(
            json.loads((ROOT/f"data/{name}.json").read_text(encoding="utf-8"))
            for name in ("layout","audit","feasibility")
        )
        cls.results=run_feasibility(cls.layout,cls.audit,cls.config)

    def test_original_kitchen_witness_and_reversible_options(self):
        cases=self.results["kitchen"]
        self.assertEqual(cases["K02"]["width_mm"],415)
        self.assertFalse(cases["K14"]["target_met"])
        self.assertTrue(cases["K15"]["target_met"])
        self.assertFalse(cases["K13"]["target_met"])
        self.assertTrue(cases["K12"]["target_met"])
        self.assertTrue(cases["K22"]["target_met"])
        self.assertTrue(cases["K23"]["target_met"])
        self.assertFalse(cases["K21"]["target_met"])

    def test_open_pose_does_not_hide_swing_or_parking_failure(self):
        cases=self.results["kitchen"]
        self.assertTrue(cases["K09"]["target_met"])
        self.assertIn("W32",cases["K09"]["swing_hits"])
        self.assertTrue(cases["K17"]["living_sector"]["T04"]["35"])
        self.assertTrue(cases["K17"]["living_sector"]["T06"]["35"])
        self.assertTrue(cases["K17"]["living_sector"]["T06"]["33"])
        slide=self.results["slide"]
        self.assertGreater(slide["required_mm"],max(slide["available_mm"].values()))

    def test_fixed_door_caps_and_reversible_conditions_are_distinct(self):
        rows=self.results["narrow"]
        self.assertEqual(rows["N01"]["aperture_cap_mm"],{"D07":630,"D08":630})
        self.assertLess(rows["N01"]["B78"]["width_mm"],650)
        self.assertTrue(rows["N04"]["B78"]["target_met"])
        self.assertFalse(rows["N05"]["B78"]["target_met"])
        self.assertFalse(rows["N07"]["B78"]["target_met"])
        stress=self.config["narrow"][4]
        overrides=portal_case(self.layout,["D07","D08"],stress)["door_overrides"]
        self.assertEqual(set(overrides),{"D07","D08"})
        self.assertTrue(all("span" not in door for door in overrides.values()))

    def test_bedroom_target_and_full_routes_with_posture(self):
        values=self.results["dining"]
        self.assertFalse(values["C03"]["same_side_overlap"])
        self.assertTrue(all(not route["blockers"] for route in values["C01"]["routes"].values()))
        self.assertTrue(all(not route["blockers"] for route in values["C03"]["routes"].values()))
        self.assertIn("D01",values["C02"]["routes"]["T03"]["blockers"])
        self.assertEqual(values["C02"]["routes"]["T03"]["width_mm"],615)
        self.assertEqual(values["C05"]["routes"]["T03"]["width_mm"],630)
        self.assertIn("人L08",values["C06"]["routes"]["T06"]["blockers"])
        self.assertIn("人L09",values["C07"]["routes"]["T11"]["blockers"])
        self.assertEqual(self.config["paths"]["N"]["target_mm"],625)


if __name__ == "__main__":
    unittest.main()
