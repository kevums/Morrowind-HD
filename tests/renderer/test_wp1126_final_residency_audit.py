from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1126FinalResidencyAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1126-final-residency-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_runtime_residency_is_reconstructed_exactly(self) -> None:
        report = self.report
        exact = report["exact_instance_reconstruction"]
        self.assertTrue(report["resident_reconstruction_exact"])
        self.assertEqual(report["reconstructed_resident_count"], 168)
        self.assertEqual(exact["active_reference_count"], 168)
        self.assertEqual(exact["match_failure_count"], 0)
        self.assertLess(exact["maximum_match_error"], 0.01)
        self.assertEqual(exact["suspension_mismatch_count"], 0)

    def test_all_near_owned_references_are_resident(self) -> None:
        exact = self.report["exact_instance_reconstruction"]
        self.assertEqual(exact["exact_near_reference_count"], 121)
        self.assertEqual(exact["exact_missing_near_reference_count"], 2)

    def test_visible_mid_distance_band_is_incomplete(self) -> None:
        far = self.report["far_visible_audit"]
        self.assertEqual(far["in_view_reference_count"], 39)
        self.assertEqual(far["in_view_resident_reference_count"], 24)
        self.assertEqual(far["in_view_missing_reference_count"], 15)
        self.assertEqual(far["in_view_missing_record_types"], {"STAT": 15})
        self.assertEqual(far["resident_outside_retention_count"], 15)

    def test_memory_floor_is_the_terminal_limit(self) -> None:
        capture = self.report["capture_residency_update"]
        terminal = self.report["terminal_residency_update"]
        self.assertFalse(capture["memory_blocked"])
        self.assertEqual(capture["before_activation_available_bytes"], 16_293_888)
        self.assertEqual(capture["shortfall_bytes"], 0)
        self.assertTrue(terminal["memory_blocked"])
        self.assertEqual(terminal["residents"], 186)
        self.assertEqual(terminal["activation_memory_floor_bytes"], 8_388_608)
        self.assertEqual(terminal["before_activation_available_bytes"], 8_167_424)
        self.assertEqual(terminal["shortfall_bytes"], 221_184)

    def test_claim_boundaries_remain_open(self) -> None:
        claims = self.report["claims"]
        self.assertFalse(claims["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(claims["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(claims["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
