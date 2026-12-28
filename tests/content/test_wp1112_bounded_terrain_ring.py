from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1112BoundedTerrainRingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1112-base-morrowind-bounded-terrain-ring-rpcs3-0002/bounded-terrain-ring-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1112-bounded-terrain-ring.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1112-owned-base-morrowind-bounded-terrain-ring-rpcs3-v1/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 7)
        self.assertEqual(self.verification["checks_total"], 7)

    def test_exact_bounded_cell_ring_is_registered(self) -> None:
        self.assertEqual(len(self.verification["active_cells"]), 9)
        self.assertIn([-2, -9], self.verification["active_cells"])
        self.assertEqual(self.verification["neighbor_initial_references"], 0)
        self.assertEqual(self.stage["exterior_active_grid_radius"], 1)
        self.assertEqual(self.stage["exterior_active_cell_capacity"], 9)

    def test_terrain_draws_expand_without_allocation_failure(self) -> None:
        for run in (self.verification["accepted_run"], self.verification["repeat_run"]):
            self.assertEqual(run["terrain_base_submitted"], 31)
            self.assertEqual(run["terrain_unique_draws"], 32)
            self.assertEqual(run["world_draws"], 469)
        self.assertTrue(self.report["decision"]["bounded_terrain_ring_accepted_on_rpcs3"])

    def test_adjacent_land_hypothesis_is_rejected(self) -> None:
        self.assertFalse(self.verification["missing_adjacent_land_hypothesis_accepted"])
        self.assertEqual(self.verification["next_candidate"], "native_simple_water_surface_routing")
        self.assertGreater(self.verification["accepted_run"]["blank_pixels"], 5000)
        self.assertGreater(self.verification["repeat_run"]["blank_pixels"], 5000)

    def test_open_boundaries_are_not_hidden(self) -> None:
        self.assertFalse(self.verification["session_completion_accepted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["foliage_established"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
