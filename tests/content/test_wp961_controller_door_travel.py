from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp961-owned-door-activation-rpcs3-0005"


class Wp961ControllerDoorTravelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_door_activation_rpcs3_wp961.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp961-ps3-controller-door-travel.patch"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp961-controller-door-travel.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp961-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.verification = json.loads(
            (EVIDENCE / "door-transition-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0140-bound-ps3-controller-door-travel.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_owner_only_controller_image(self) -> None:
        for token in (
            "6b6fc1620f9044956aba95e91bc0ef8978bc02f82dc8f57d3c2287ed664d8c76",
            "7ee812da12f8392f9cd6afeb1213c1a8fe4fb00c0b70c6c8972e2c9d740f071c",
            'INITIAL_CELL = "Unknown Shipwreck, Cabin"',
            '"openmw_action_id": 9',
            '"direct_player_position_write": False',
            '"direct_teleport": False',
            '"engine_console_used": False',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_and_rsx_contain_bounded_ordinary_path(self) -> None:
        for token in (
            "OPENMW_PS3_WP961_DOOR_ACTION",
            "mControllerManager->buttonPressed",
            "A_Activate",
            "ps3ExteriorActiveGridRadius = 0",
            "OPENMW_PS3_EXTERIOR_GRID_POLICY",
            "OPENMW_PS3_EXTERIOR_PRELOAD_MEMORY_POLICY",
            "OPENMW_PS3_REGION_SOUND_MEMORY_POLICY",
        ):
            self.assertIn(token, self.overlay)
        for token in (
            "OPENMW_PS3_WP961_DOOR_READBACK_CONFIG",
            "DoorTransitionReadyMarkerPath",
            "OPENMW_PS3_NATIVE_WORLD_READBACK_RETAIN",
        ):
            self.assertIn(token, self.rsx)

    def test_real_door_action_sequence_and_destination_passed(self) -> None:
        self.assertTrue(self.result["wp961_gate_passed"])
        self.assertTrue(self.result["wp961_action_sequence_ordered"])
        self.assertEqual(self.result["wp961_focus_ref_id"], "in_de_ship_cabindoor")
        self.assertEqual(self.result["wp961_destination_type"], "exterior")
        self.assertEqual(self.result["wp961_destination_grid_x"], 16)
        self.assertEqual(self.result["wp961_destination_grid_y"], 4)
        self.assertFalse(self.result["wp961_direct_player_position_write"])
        self.assertFalse(self.result["wp961_direct_teleport"])
        self.assertFalse(self.result["wp961_engine_console_used"])

    def test_exterior_window_and_low_memory_policies_passed(self) -> None:
        self.assertEqual(self.result["wp961_exterior_active_grid_radius"], 0)
        self.assertTrue(self.result["wp961_departed_interior_cache_trimmed"])
        self.assertEqual(self.result["wp961_target_exterior_cell_load_count"], 1)
        self.assertEqual(self.result["wp961_other_exterior_cell_load_count"], 0)
        self.assertTrue(self.result["wp961_region_sound_suppressed"])
        self.assertEqual(self.result["wp961_region_sound_reserve_bytes"], 25165824)
        self.assertIn("Loading cell Azura's Coast Region (16, 4)", self.tty)
        self.assertNotIn("Loading cell Azura's Coast Region (15, 4)", self.tty)

    def test_unique_exterior_readback_and_later_present_passed(self) -> None:
        self.assertTrue(self.result["wp961_readback_independent_passed"])
        self.assertEqual(self.result["wp961_readback_width"], 1280)
        self.assertEqual(self.result["wp961_readback_height"], 720)
        self.assertEqual(
            self.result["wp961_readback_world_region_nonblack_pixels"], 664269
        )
        self.assertEqual(
            self.verification["sha256"],
            "bdd1246f849bbc681ff152e993e88e0efce3f3c2a39d7633cc79c1ac6ea333da",
        )
        self.assertEqual(self.result["wp961_post_transition_presented_frame"], 360)
        self.assertEqual(self.result["wp961_post_transition_frame_world_draws"], 22)

    def test_audio_remains_active_without_allocation_failure(self) -> None:
        self.assertIn("OPENMW_PS3_AUDIO_STREAM_CONFIG", self.tty)
        self.assertIn("OPENMW_PS3_REGION_SOUND_MEMORY_POLICY", self.tty)
        self.assertNotIn("std::bad_alloc", self.tty)
        self.assertEqual(self.result["cell_enomem_lines"], 0)
        self.assertEqual(self.result["fatal_lines"], 0)

    def test_full_audit_selects_cross_cell_controller_streaming(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-962")
        self.assertIn("cell boundary", self.audit["next_work"]["objective"])

    def test_physical_and_tes3mp_gates_remain_explicitly_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp961_hardware_package_created"])
        self.assertFalse(hardware["wp961_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence", self.adr)
        self.assertIn("No CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
