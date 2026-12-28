from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1113BoundedSimpleWaterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1113-base-morrowind-bounded-simple-water-rpcs3-0002/bounded-simple-water-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1113-bounded-simple-water.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1113-owned-base-morrowind-bounded-simple-water-rpcs3-v1/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 8)
        self.assertEqual(self.verification["checks_total"], 8)

    def test_bounded_geometry_contract(self) -> None:
        self.assertEqual(self.stage["water_geometry_primitive"], "triangles")
        self.assertEqual(self.stage["water_geometry_vertices"], 6400)
        self.assertEqual(self.stage["water_geometry_indices"], 9600)
        self.assertEqual(self.stage["water_normals_binding"], "per_vertex")
        self.assertTrue(self.stage["water_draw_callback_removed"])

    def test_water_reaches_native_rsx_twice(self) -> None:
        for run in (self.verification["accepted_run"], self.verification["repeat_run"]):
            self.assertEqual(run["water_mapped_program"], "world_lit")
            self.assertTrue(run["water_downstream_accepted"])
            self.assertEqual(run["world_draws"], 469)
        self.assertTrue(self.report["decision"]["bounded_simple_water_accepted_on_rpcs3"])

    def test_expensive_water_features_stay_disabled(self) -> None:
        contract = self.report["water_contract"]
        self.assertFalse(contract["shader_water"])
        self.assertFalse(contract["reflection"])
        self.assertFalse(contract["refraction"])
        self.assertFalse(contract["ripples"])

    def test_residual_blank_has_a_different_cause(self) -> None:
        self.assertFalse(self.verification["water_explains_residual_blank_hypothesis_accepted"])
        self.assertGreater(self.verification["accepted_run"]["blank_pixels"], 5000)
        self.assertGreater(self.verification["repeat_run"]["blank_pixels"], 5000)
        self.assertEqual(self.verification["next_candidate"], "stationary_local_reference_settling")

    def test_open_boundaries_are_not_hidden(self) -> None:
        self.assertFalse(self.verification["session_completion_accepted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["foliage_established"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
