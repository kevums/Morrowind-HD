from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp963-owned-dynamic-residency-rpcs3-0001"


class Wp963DynamicExteriorResidencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_dynamic_residency_rpcs3_wp963.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-dynamic-residency-rpcs3-wp963.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp963-ps3-dynamic-exterior-residency.patch"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp963-dynamic-exterior-residency.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp963-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.verification = json.loads(
            (EVIDENCE / "dynamic-residency-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0142-dynamic-ps3-exterior-reference-residency.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_owner_only_dynamic_image(self) -> None:
        for token in (
            "347dbd24347c1afb26b2d18715ea7a8f2a75fbed644d6367a307d6bc4018c93a",
            "9a4f50a5f18cf6dbb153d905d3d8da2e96d494ffceeeba7e1f31c473bea3f679",
            '"exterior_reference_activation_radius": 2048',
            '"exterior_reference_retirement_radius": 2560',
            '"exterior_reference_activation_memory_floor_bytes": 2 * 1024 * 1024',
            '"dynamic_exterior_reference_residency": True',
            '"diagnostic_bounded_exterior_reference_insert": False',
            '"direct_player_position_write": False',
            '"direct_teleport": False',
            '"engine_console_used": False',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_contains_dynamic_residency_policy(self) -> None:
        for token in (
            "ps3ExteriorReferenceActivationRadius = 2048.0F",
            "ps3ExteriorReferenceRetirementRadius = 2560.0F",
            "ps3ExteriorResidencyUpdateDistance = 256.0F",
            "ps3ExteriorActivationMemoryFloorBytes = 2u * 1024u * 1024u",
            "OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER",
            "event=activate",
            "event=retire",
            "OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE",
            "addObjectToScene(reference.mPtr)",
            "removeObjectFromScene(reference.mPtr)",
            "clearNativeWorldResourceCache",
            "flushUnrefQueueAndWait",
            "malloc_trim(0)",
        ):
            self.assertIn(token, self.overlay)

    def test_controller_route_and_cell_lifecycle_passed(self) -> None:
        self.assertTrue(self.result["wp963_gate_passed"])
        self.assertTrue(self.result["wp963_door_action_sequence_ordered"])
        self.assertTrue(self.result["wp963_wp962_controller_route_ordered"])
        self.assertTrue(self.result["wp963_controller_move_sequence_ordered"])
        self.assertTrue(self.result["wp963_controller_stayed_in_target_cell"])
        self.assertAlmostEqual(
            self.result["wp963_controller_displacement"], 3506.523488
        )
        self.assertEqual(self.result["wp963_source_cell_load_count"], 1)
        self.assertEqual(self.result["wp963_source_cell_unload_count"], 1)
        self.assertEqual(self.result["wp963_target_cell_load_count"], 1)
        self.assertFalse(self.result["wp963_direct_player_position_write"])
        self.assertFalse(self.result["wp963_direct_teleport"])
        self.assertFalse(self.result["wp963_engine_console_used"])

    def test_activation_retirement_and_memory_gate_passed(self) -> None:
        self.assertTrue(self.result["wp963_source_and_target_residency_registered"])
        self.assertEqual(self.result["wp963_target_initial_resident_references"], 27)
        self.assertEqual(self.result["wp963_target_initial_dormant_references"], 135)
        self.assertEqual(self.result["wp963_activation_events"], 14)
        self.assertEqual(self.result["wp963_retirement_events"], 21)
        self.assertEqual(self.result["wp963_source_route_retirement_events"], 21)
        self.assertEqual(self.result["wp963_target_route_activation_events"], 10)
        self.assertEqual(self.result["wp963_residency_update_summaries"], 21)
        self.assertFalse(self.result["wp963_memory_blocked"])
        self.assertEqual(self.result["cell_enomem_lines"], 0)
        self.assertEqual(self.result["fatal_lines"], 0)
        self.assertNotIn("std::bad_alloc", self.tty)

    def test_later_framebuffer_and_presentation_passed(self) -> None:
        for token in (
            "wp963-dynamic-residency.enabled",
            "openmw_ps3_wp963_dynamic_residency_ready.txt",
            "openmw_ps3_wp963_dynamic_residency_frame.ppm",
            "OPENMW_PS3_WP963_DYNAMIC_RESIDENCY_READBACK",
        ):
            self.assertIn(token, self.rsx)
        self.assertTrue(self.result["wp963_readback_independent_passed"])
        self.assertEqual(self.result["wp963_readback_width"], 1280)
        self.assertEqual(self.result["wp963_readback_height"], 720)
        self.assertEqual(
            self.result["wp963_readback_world_region_nonblack_pixels"], 672909
        )
        self.assertEqual(
            self.verification["sha256"],
            "732834ecb08f4b0fae77016629c905b024c761fb9052dcdaadc9b6606609771f",
        )
        self.assertEqual(self.result["wp963_post_move_presented_frame"], 1680)
        self.assertEqual(self.result["wp963_post_move_frame_world_draws"], 7)

    def test_runner_requires_both_residency_directions(self) -> None:
        for token in (
            "$sourceRetirementMatches.Count -gt 0",
            "$targetActivationMatches.Count -gt 0",
            "$activatedInSummary -gt 0",
            "$retiredInSummary -gt 0",
            "-not $memoryBlocked",
            "$dynamicDisplacement -ge 3500.0",
            "$result.cell_enomem_lines -eq 0",
            "-not $stdBadAllocObserved",
            "-not $fatalDiagnosticObserved",
        ):
            self.assertIn(token, self.runner)

    def test_full_audit_selects_return_traversal(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertTrue(self.report["dynamic_residency_policy"]["ps3_release_default"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-964")
        self.assertIn("return traversal", self.audit["next_work"]["objective"])
        self.assertIn("reload", self.audit["next_work"]["first_gate"])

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
        self.assertFalse(hardware["wp963_hardware_package_created"])
        self.assertFalse(hardware["wp963_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No WP963 hardware package was created", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
