from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1049CleanCompactKeysSharedEngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1049-clean-compact-keys-shared-engine-regression.json"
            ).read_text()
        )
        cls.tes3mp_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-v1/result.json"
            ).read_text()
        )
        cls.single_player_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1049-owned-goty-single-player-clean-compact-keys-rpcs3-v1/result.json"
            ).read_text()
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1049-product-requirements-audit.json").read_text()
        )

    def test_formal_verifier_accepts_both_session_gates(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 14)
        self.assertEqual(self.report["checks_total"], 14)
        self.assertEqual(
            self.report["classification"],
            "clean_shared_engine_single_player_and_tes3mp_regression_pass",
        )

    def test_same_clean_eboot_has_explicit_session_layers(self) -> None:
        self.assertEqual(
            self.tes3mp_stage["eboot_sha256"],
            self.single_player_stage["eboot_sha256"],
        )
        self.assertEqual(self.tes3mp_stage["explicit_session_selector"], "tes3mp")
        self.assertEqual(
            self.single_player_stage["explicit_session_selector"], "single-player"
        )
        self.assertTrue(self.tes3mp_stage["tes3mp_extra_session_network_layer"])
        self.assertFalse(
            self.single_player_stage["tes3mp_extra_session_network_layer"]
        )

    def test_deep_observers_are_removed_and_compact_keys_remain(self) -> None:
        for stage in (self.tes3mp_stage, self.single_player_stage):
            self.assertEqual(stage["removed_deep_observer_count"], 10)
            self.assertFalse(stage["deep_trace_sentinels_present"])
            self.assertTrue(stage["compact_quaternion_keys_retained"])
            self.assertEqual(stage["quaternion_key_element_bytes"], 20)
            self.assertEqual(
                stage["only_payload_change_from_source"],
                "replace USRDIR/EBOOT.BIN",
            )

    def test_clean_tes3mp_exterior_actor_reaches_rsx(self) -> None:
        runtime = self.report["runtime"]["tes3mp"]
        self.assertEqual(runtime["actor_draws_submitted"], 21)
        self.assertEqual(runtime["actor_updated_draws_submitted"], 21)
        self.assertGreater(runtime["actor_interpolated_frames"], 0)
        self.assertEqual(runtime["world_draws"], 15)
        self.assertGreater(runtime["geometry_uploads"], 0)

    def test_clean_single_player_visible_world_skips_network(self) -> None:
        runtime = self.report["runtime"]["single_player"]
        self.assertTrue(runtime["network_layer_skipped"])
        self.assertEqual(runtime["world_draws"], 15)
        self.assertGreater(runtime["geometry_uploads"], 0)

    def test_claim_boundaries_and_next_pixel_gate_are_explicit(self) -> None:
        claims = self.report["claims"]
        self.assertTrue(claims["clean_single_player_rpcs3_start_to_visible_world"])
        self.assertTrue(claims["clean_tes3mp_rpcs3_start_to_visible_world"])
        self.assertTrue(claims["clean_tes3mp_exterior_actor_native_submission"])
        self.assertFalse(claims["tes3mp_exterior_actor_pixel_visible"])
        self.assertFalse(claims["tes3mp_sustained_session"])
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1050")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])


if __name__ == "__main__":
    unittest.main()
