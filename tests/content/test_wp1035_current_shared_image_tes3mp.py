from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1035CurrentSharedImageTes3mpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/multiplayer/wp1035-current-shared-image-tes3mp-visible-cabin.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-0001/current-shared-image-tes3mp-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp1035-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )

    def test_exact_current_eboot_is_reused(self) -> None:
        shared = self.report["shared_image_control"]
        self.assertEqual(shared["source_work_package"], "WP-1028")
        self.assertEqual(
            shared["eboot_sha256"],
            "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3",
        )
        self.assertTrue(shared["shared_engine_renderer_input_display_content_identical"])

    def test_stage_delta_is_session_selection_only(self) -> None:
        shared = self.report["shared_image_control"]
        self.assertEqual(shared["added_to_source"], [])
        self.assertEqual(
            shared["changed_from_source"], ["USRDIR/openmw/session-mode.txt"]
        )
        self.assertEqual(
            shared["removed_from_source"],
            ["USRDIR/openmw/wp894-single-player.enabled"],
        )
        self.assertFalse(shared["production_behavior_changed"])

    def test_decoder_and_server_are_proven(self) -> None:
        runtime = self.report["runtime"]
        self.assertEqual(runtime["decoder_observed"], "Interpreter (static)")
        self.assertTrue(runtime["decoder_request_honored"])
        self.assertTrue(runtime["tes3mp_server_preserved"])

    def test_tes3mp_packet_sequence_passes(self) -> None:
        self.assertEqual(self.report["runtime"]["packet_ids"], [16, 220, 139])
        self.assertTrue(self.report["claims"]["tes3mp_current_image_admission_and_base_info"])

    def test_shipwreck_cabin_is_presented_and_nonblack(self) -> None:
        runtime = self.report["runtime"]
        self.assertEqual(runtime["initial_cell"], "Unknown Shipwreck, Cabin")
        self.assertEqual(runtime["native_world_draws"], 15)
        self.assertEqual(runtime["readback_dimensions"], [1280, 720])
        self.assertGreater(runtime["readback_world_region_nonblack_pixels"], 0)
        self.assertTrue(runtime["passed"])

    def test_formal_verifier_passes_all_checks(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 11)
        self.assertEqual(self.formal["checks_total"], 11)

    def test_remote_actor_is_the_next_separate_gate(self) -> None:
        self.assertFalse(
            self.report["claims"][
                "tes3mp_current_image_remote_actor_create_update_render_remove"
            ]
        )
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1036")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1036")

    def test_physical_claims_remain_open(self) -> None:
        claims = self.report["claims"]
        self.assertFalse(claims["single_player_physical_start_to_visible_world"])
        self.assertFalse(claims["tes3mp_physical_start_to_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        self.assertFalse(self.audit["completion_claimed"])

    def test_stage_and_runner_encode_the_same_boundary(self) -> None:
        stager = (
            ROOT / "tools/stage_owned_goty_tes3mp_current_shared_image_wp1035.py"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT
            / "scripts/run-owned-goty-tes3mp-current-shared-image-rpcs3-wp1035.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn('SESSION_DATA = b"tes3mp\\n"', stager)
        self.assertIn("ExpectedSessionMode', 'Tes3mp'", runner)
        self.assertIn("ppu_decoder_request_honored", runner)
        self.assertIn("tes3mp_server_preserved", runner)

    def test_owner_content_is_linked_not_redistributed(self) -> None:
        self.assertTrue(
            self.report["shared_image_control"]["owner_content_linked_not_copied"]
        )


if __name__ == "__main__":
    unittest.main()
