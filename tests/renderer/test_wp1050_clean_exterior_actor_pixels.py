from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1050CleanExteriorActorPixelsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1050-clean-exterior-actor-pixels.json"
            ).read_text()
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1050-owned-goty-tes3mp-clean-exterior-actor-ab-rpcs3-v1/result.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1050-product-requirements-audit.json"
            ).read_text()
        )
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-clean-exterior-actor-ab-rpcs3-wp1050.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_formal_verifier_accepts_two_independent_runs(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 14)
        self.assertEqual(self.report["checks_total"], 14)
        self.assertEqual(len(self.report["runtime"]), 2)

    def test_stage_reuses_clean_image_with_only_four_controls(self) -> None:
        self.assertTrue(self.stage["exact_clean_wp1049_eboot_reused"])
        self.assertTrue(self.stage["compact_quaternion_keys_retained"])
        self.assertFalse(self.stage["deep_trace_sentinels_present"])
        self.assertEqual(self.stage["source_files"], 384)
        self.assertEqual(self.stage["stage_files"], 388)
        self.assertEqual(len(self.stage["only_payload_changes_from_wp1049"]), 4)

    def test_both_runs_repeat_ordinary_actor_pixel_contribution(self) -> None:
        for run in self.report["runtime"]:
            self.assertEqual(run["actor_draws_submitted"], 21)
            self.assertEqual(run["actor_updated_draws_submitted"], 21)
            self.assertGreater(run["substantial_differing_pixels"], 49_000)
            self.assertGreater(
                run["largest_component"]["fraction_of_substantial"], 0.85
            )
            self.assertGreater(
                run["substantial_rgb_absolute_delta_fraction"], 0.94
            )

    def test_background_drift_is_explicit_and_not_the_actor_proof(self) -> None:
        self.assertFalse(self.report["claims"]["background_drift_absent"])
        for run in self.report["runtime"]:
            self.assertTrue(run["background_drift_observed"])
            bbox = run["substantial_bounding_box"]
            self.assertLessEqual(bbox["width"], 244)
            self.assertLessEqual(bbox["height"], 444)

    def test_runner_forces_exterior_and_keeps_physical_claim_open(self) -> None:
        self.assertIn("--stock-world-lifecycle-exterior-confirmed", self.runner)
        self.assertIn("wp1050_physical_ps3_evidence = $false", self.runner)
        claims = self.report["claims"]
        self.assertTrue(claims["clean_tes3mp_ordinary_exterior_actor_pixel_visible"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])

    def test_audit_advances_to_sustained_session_without_hardware_request(self) -> None:
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1051")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertTrue(self.audit["next_work"]["cecha_b_deferred"])


if __name__ == "__main__":
    unittest.main()
