from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1114StationaryLocalSettlingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1114-base-morrowind-stationary-local-settling-rpcs3-0003/stationary-local-settling-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1114-stationary-local-settling.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1114-owned-base-morrowind-stationary-local-settling-rpcs3-v2/result.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)

    def test_stationary_contract_is_bounded(self) -> None:
        self.assertTrue(self.stage["stationary_local_settling_release_default"])
        self.assertTrue(self.stage["stationary_settling_armed_after_chargen_resume"])
        self.assertTrue(self.stage["stationary_candidate_required"])
        self.assertEqual(self.stage["stationary_local_resident_target"], 96)
        self.assertEqual(self.stage["stationary_local_activation_budget"], 8)
        self.assertEqual(self.stage["stationary_local_activation_radius"], 2048)
        self.assertEqual(self.stage["stationary_local_memory_floor_bytes"], 8 * 1024 * 1024)

    def test_chargen_boundary_is_preserved_twice(self) -> None:
        self.assertTrue(self.verification["checks"]["chargen_boundary_repeat"])
        self.assertTrue(self.verification["checks"]["post_chargen_arm_order_repeat"])
        self.assertTrue(self.report["decision"]["chargen_boundary_preserved"])

    def test_stationary_progress_and_memory_repeat(self) -> None:
        for run in (self.verification["accepted_run"], self.verification["repeat_run"]):
            self.assertEqual(run["maximum_exterior_residents"], 128)
            self.assertEqual(run["residency_updates"], 16)
            self.assertEqual(run["memory_blocked_updates"], 0)
            self.assertGreaterEqual(run["minimum_update_available_bytes"], 8 * 1024 * 1024)

    def test_pre_chargen_variant_is_rejected(self) -> None:
        rejected = self.verification["rejected_v1"]
        self.assertEqual(rejected["classification"], "rejected_pre_chargen_arm_polluted_boundary")
        self.assertEqual(rejected["collision_skeleton_residents"], 30)
        self.assertFalse(rejected["wp1061_gate_passed"])
        self.assertFalse(self.report["rejected_v1"]["accepted_evidence"])

    def test_open_boundaries_are_not_hidden(self) -> None:
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["session_completion_accepted"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["pale_and_blue_surface_gaps_closed"])
        self.assertFalse(self.report["decision"]["hardware_package_created"])
        self.assertFalse(self.report["decision"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
