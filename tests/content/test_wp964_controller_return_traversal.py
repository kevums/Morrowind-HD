from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp964-owned-return-traversal-rpcs3-0004"


class Wp964ControllerReturnTraversalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_return_traversal_rpcs3_wp964.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-return-traversal-rpcs3-wp964.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp964-ps3-controller-return-traversal.patch"
        ).read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp964-controller-return-traversal.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp964-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.verification = json.loads(
            (EVIDENCE / "return-traversal-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0143-controller-return-exterior-traversal.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_owner_only_return_image(self) -> None:
        for token in (
            "5677cd75d33e53b6daa6d43311efb21ba1156e5d9fa37ee28448f798a426dc0a",
            "a7099ce1cfbcb86ceb5237abdf80161b056cc4f7da6a70a9a103bf0f6ea830a0",
            '"return_traversal_requires_prior_dynamic_residency": True',
            '"return_traversal_requires_revisited_cell_reload": True',
            '"direct_player_position_write": False',
            '"direct_teleport": False',
            '"engine_console_used": False',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_uses_normal_reverse_controller_route(self) -> None:
        for token in (
            "wp964-return-traversal.enabled",
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_CONFIG",
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_MOVE",
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_BOUNDARY",
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_COMPLETE",
            "left_y=32767 left_x=-32768",
            "Ps3ReturnTraversalBoundaryClearance = 512.0F",
        ):
            self.assertIn(token, self.overlay)

    def test_ordered_return_and_exact_cell_lifecycle_passed(self) -> None:
        self.assertTrue(self.result["wp964_gate_passed"])
        self.assertTrue(self.result["wp964_controller_sequence_ordered"])
        self.assertEqual((self.result["wp964_source_grid_x"], self.result["wp964_source_grid_y"]), (16, 5))
        self.assertEqual((self.result["wp964_destination_grid_x"], self.result["wp964_destination_grid_y"]), (16, 4))
        self.assertGreaterEqual(self.result["wp964_boundary_clearance"], 512.0)
        self.assertAlmostEqual(self.result["wp964_displacement"], 4085.819504)
        self.assertEqual(self.result["wp964_source_cell_load_count"], 2)
        self.assertEqual(self.result["wp964_source_cell_unload_count"], 1)
        self.assertEqual(self.result["wp964_target_cell_load_count"], 1)
        self.assertEqual(self.result["wp964_target_cell_unload_count"], 1)
        self.assertFalse(self.result["wp964_direct_player_position_write"])
        self.assertFalse(self.result["wp964_direct_teleport"])
        self.assertFalse(self.result["wp964_engine_console_used"])

    def test_revisited_residency_and_memory_gate_passed(self) -> None:
        self.assertEqual(self.result["wp964_source_residency_registration_count"], 2)
        self.assertEqual(self.result["wp964_target_residency_registration_count"], 1)
        self.assertTrue(self.result["wp964_revisited_source_registered"])
        self.assertEqual(self.result["wp964_revisited_source_resident_references"], 4)
        self.assertEqual(self.result["wp964_revisited_source_dormant_references"], 113)
        self.assertEqual(self.result["wp964_activation_events"], 4)
        self.assertEqual(self.result["wp964_retirement_events"], 14)
        self.assertEqual(self.result["wp964_residency_update_summaries"], 12)
        self.assertFalse(self.result["wp964_memory_blocked"])
        self.assertFalse(self.result["wp964_enomem_observed"])
        self.assertFalse(self.result["wp964_std_bad_alloc_observed"])
        self.assertFalse(self.result["wp964_fatal_diagnostic_observed"])
        self.assertNotIn("std::bad_alloc", self.tty)

    def test_varied_later_framebuffer_and_presentation_passed(self) -> None:
        for token in (
            "openmw_ps3_wp964_return_traversal_ready.txt",
            "openmw_ps3_wp964_return_traversal_frame.ppm",
            "OPENMW_PS3_WP964_RETURN_TRAVERSAL_READBACK",
            ">= 20U",
        ):
            self.assertIn(token, self.rsx)
        self.assertTrue(self.result["wp964_readback_independent_passed"])
        self.assertGreaterEqual(self.result["wp964_readback_frame_world_draws"], 20)
        self.assertEqual(self.result["wp964_readback_width"], 1280)
        self.assertEqual(self.result["wp964_readback_height"], 720)
        self.assertEqual(self.result["wp964_readback_world_region_nonblack_pixels"], 691088)
        self.assertEqual(self.verification["world_region_min_luma"], 3)
        self.assertEqual(self.verification["world_region_max_luma"], 704)
        self.assertEqual(
            self.verification["sha256"],
            "9f51c6d0a89e42b56e9379218f3dca7d11fc6d73d2db597e7b21085ebab7e76f",
        )
        self.assertEqual(self.result["wp964_post_return_presented_frame"], 3480)
        self.assertEqual(self.result["wp964_post_return_frame_world_draws"], 29)

    def test_runner_rejects_early_or_flat_capture(self) -> None:
        for token in (
            "$readbackFrameWorldDraws -ge 20",
            "$verification.world_region_nonblack_pixels -gt 1000",
            "$verification.world_region_min_luma -lt 200",
            "$verification.world_region_bright_pixels * 100 -lt",
            "$result.cell_enomem_lines -eq 0",
            "-not $stdBadAllocObserved",
            "-not $fatalDiagnosticObserved",
        ):
            self.assertIn(token, self.runner)

    def test_full_audit_selects_sustained_roaming(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_scenery_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-965")
        self.assertIn("sustained", self.audit["next_work"]["objective"])
        self.assertIn("multi-cell", self.audit["next_work"]["first_gate"])

    def test_physical_and_tes3mp_gates_remain_explicitly_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(hardware["single_player_physical_start_to_visible_cabin"], "pending_wp955")
        self.assertEqual(hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested")
        self.assertFalse(hardware["wp964_hardware_package_created"])
        self.assertFalse(hardware["wp964_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No WP964 hardware package was created", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
