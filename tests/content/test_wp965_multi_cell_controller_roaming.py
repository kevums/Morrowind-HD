from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp965-owned-multi-cell-roaming-rpcs3-0011"


class Wp965MultiCellControllerRoamingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_multi_cell_roaming_rpcs3_wp965.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-multi-cell-roaming-rpcs3-wp965.ps1"
        ).read_text(encoding="utf-8")
        cls.door_runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp965-ps3-multi-cell-roaming.patch"
        ).read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp965-multi-cell-controller-roaming.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp965-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.outbound = json.loads(
            (EVIDENCE / "roaming-outbound-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.returned = json.loads(
            (EVIDENCE / "roaming-return-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0144-sustained-multi-cell-controller-roaming.md"
        ).read_text(encoding="utf-8")

    def test_stage_is_independent_and_owner_only(self) -> None:
        for token in (
            "afb013253a3c5f059f4d62f82aeb4b7b47c654701d6a34dfde6a574b02231062",
            "87417ad0f5edd1085610ac1ed46cd4e3a5a7698dd315add78355337b056c82c9",
            '"multi_cell_roaming_requires_wp961_door_readback": True',
            '"multi_cell_roaming_requires_wp964_readback": False',
            '"multi_cell_roaming_minimum_frame_world_draws": 4',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_uses_normal_controller_route_and_ps3_blit_bypass(self) -> None:
        for token in (
            "wp965-multi-cell-roaming.enabled",
            "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_MOVE",
            "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_BOUNDARY",
            "OPENMW_PS3_WP965_MULTI_CELL_ROAMING_COMPLETE",
            "left_x=-32768",
            "left_x=32767",
            "OPENMW_PS3_TRANSPARENT_DEPTH_BYPASS",
            "bin->drawImplementation(renderInfo, previous);",
        ):
            self.assertIn(token, self.overlay)

    def test_ordered_round_trip_and_exact_cell_lifecycle_passed(self) -> None:
        self.assertTrue(self.result["wp965_gate_passed"])
        self.assertTrue(self.result["wp965_controller_sequence_ordered"])
        self.assertGreaterEqual(self.result["wp965_outbound_displacement"], 3500.0)
        self.assertGreaterEqual(self.result["wp965_return_displacement"], 2000.0)
        self.assertGreaterEqual(self.result["wp965_return_boundary_clearance"], 512.0)
        self.assertEqual(self.result["wp965_cell_16_4_load_count"], 2)
        self.assertEqual(self.result["wp965_cell_16_4_unload_count"], 1)
        self.assertEqual(self.result["wp965_cell_15_4_load_count"], 1)
        self.assertEqual(self.result["wp965_cell_15_4_unload_count"], 1)
        self.assertEqual(self.result["wp965_cell_16_5_load_count"], 0)
        self.assertTrue(self.result["wp965_cell_lifecycle_matched"])

    def test_repeated_residency_and_memory_gate_passed(self) -> None:
        self.assertEqual(self.result["wp965_cell_16_4_registration_count"], 2)
        self.assertEqual(self.result["wp965_cell_15_4_registration_count"], 1)
        self.assertEqual(self.result["wp965_outbound_activation_events"], 6)
        self.assertEqual(self.result["wp965_outbound_retirement_events"], 6)
        self.assertEqual(self.result["wp965_return_activation_events"], 2)
        self.assertEqual(self.result["wp965_return_retirement_events"], 3)
        self.assertEqual(self.result["wp965_residency_update_summaries"], 14)
        self.assertFalse(self.result["wp965_memory_blocked"])
        self.assertFalse(self.result["wp965_enomem_observed"])
        self.assertFalse(self.result["wp965_std_bad_alloc_observed"])
        self.assertFalse(self.result["wp965_fatal_diagnostic_observed"])

    def test_two_distinct_visible_endpoint_readbacks_passed(self) -> None:
        self.assertGreaterEqual(
            self.result["wp965_outbound_readback_frame_world_draws"], 4
        )
        self.assertGreaterEqual(
            self.result["wp965_return_readback_frame_world_draws"], 4
        )
        self.assertTrue(self.result["wp965_outbound_readback_verified"])
        self.assertTrue(self.result["wp965_return_readback_verified"])
        self.assertTrue(self.result["wp965_readbacks_varied"])
        self.assertEqual(
            self.outbound["sha256"],
            "74be647511a0d4357704a98fd79d4261167818853a0a1a9dc22533eb49ca4a8e",
        )
        self.assertEqual(
            self.returned["sha256"],
            "5e220815857a4e0db14d45e3e6ac378cde77d52939cb36505d8c0da7702b7ca9",
        )
        self.assertNotEqual(self.outbound["sha256"], self.returned["sha256"])
        self.assertEqual(self.result["wp965_post_complete_presented_frame"], 1560)
        self.assertEqual(self.result["wp965_post_complete_frame_world_draws"], 21)

    def test_runner_rejects_invalid_routes_or_flat_frames(self) -> None:
        for token in (
            "$outboundDisplacement -ge 3500.0",
            "$returnDisplacement -ge 2000.0",
            "$returnClearance -ge 512.0",
            "$Check.value.world_region_nonblack_pixels -gt 1000",
            "$Check.value.world_region_min_luma -lt 200",
            "$Check.value.world_region_bright_pixels * 100 -lt",
            "$capturesVaried",
            "$result.cell_enomem_lines -eq 0",
        ):
            self.assertIn(token, self.runner)
        self.assertIn("$descendantRoamingRoute", self.door_runner)

    def test_full_audit_selects_exterior_rendering_gap(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_scenery_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-966")
        self.assertIn("overbright", self.audit["next_work"]["objective"])
        self.assertIn("terrain", self.audit["next_work"]["first_gate"])

    def test_physical_and_tes3mp_gates_remain_explicitly_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"], "pending_wp955"
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertFalse(hardware["wp965_hardware_package_created"])
        self.assertFalse(hardware["wp965_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No WP965 hardware package was created", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
