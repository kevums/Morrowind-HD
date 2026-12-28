from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp962-owned-exterior-streaming-rpcs3-0017"


class Wp962BoundedExteriorStreamingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_exterior_streaming_rpcs3_wp962.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-exterior-streaming-rpcs3-wp962.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp962-ps3-bounded-exterior-streaming.patch"
        ).read_text(encoding="utf-8")
        cls.heap_overlay = (
            ROOT / "overlays/psl1ght-e965e3d8/wp962-batched-64k-heap-regions.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp962-bounded-exterior-streaming.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp962-product-requirements-audit.json").read_text(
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
            (EVIDENCE / "exterior-streaming-frame-verification.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0141-bound-ps3-exterior-reference-insertion.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_owner_only_controller_image(self) -> None:
        for token in (
            "da39f634c116f5777c99e3e8110a660127fa2ed154bb975902c619d625b7c4ff",
            "8756c04a02481c068587e05a0c3235a215400b4727cba37795bf281a3e1b3420",
            '"diagnostic_exterior_reference_radius": 2048',
            '"dynamic_exterior_reference_residency": False',
            '"direct_player_position_write": False',
            '"direct_teleport": False',
            '"engine_console_used": False',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
        ):
            self.assertIn(token, self.stager)

    def test_overlays_contain_allocator_and_bounded_load_policies(self) -> None:
        for token in (
            "OPENMW_PS3_WP962_EXTERIOR_STREAMING_CONFIG",
            "OPENMW_PS3_WP962_REFERENCE_BOUND",
            "ps3ExteriorInitialReferenceRadius = 2048.0F",
            "clearNativeWorldResourceCache",
            "clearTerrainViewCache",
            "flushUnrefQueueAndWait",
            "suspendMusicForLoading",
            "malloc_trim(0)",
        ):
            self.assertIn(token, self.overlay)
        self.assertIn("#define MEM_REGION_SIZE", self.heap_overlay)
        self.assertIn("(128*1024)", self.heap_overlay)

    def test_controller_crossing_and_adjacent_destination_passed(self) -> None:
        self.assertTrue(self.result["wp962_gate_passed"])
        self.assertTrue(self.result["wp962_controller_probe_sequence_ordered"])
        self.assertEqual(self.result["wp962_selected_axis"], "left_y")
        self.assertEqual(self.result["wp962_selected_boundary"], "north")
        self.assertEqual(self.result["wp962_source_grid_x"], 16)
        self.assertEqual(self.result["wp962_source_grid_y"], 4)
        self.assertEqual(self.result["wp962_destination_grid_x"], 16)
        self.assertEqual(self.result["wp962_destination_grid_y"], 5)
        self.assertAlmostEqual(self.result["wp962_displacement"], 3561.985438)
        self.assertFalse(self.result["wp962_direct_player_position_write"])
        self.assertFalse(self.result["wp962_direct_teleport"])
        self.assertFalse(self.result["wp962_engine_console_used"])

    def test_reference_bound_is_explicitly_diagnostic(self) -> None:
        self.assertTrue(self.result["wp962_diagnostic_reference_bound_observed"])
        self.assertEqual(self.result["wp962_destination_retained_reference_count"], 27)
        self.assertEqual(self.result["wp962_destination_deferred_reference_count"], 135)
        self.assertFalse(
            self.report["diagnostic_reference_bound"][
                "dynamic_exterior_reference_residency"
            ]
        )
        self.assertFalse(self.report["diagnostic_reference_bound"]["release_default"])
        self.assertIn("Causal initial-load proof only", self.report[
            "diagnostic_reference_bound"
        ]["interpretation"])

    def test_cell_lifecycle_allocator_and_readback_passed(self) -> None:
        self.assertEqual(self.result["wp962_source_cell_load_count"], 1)
        self.assertEqual(self.result["wp962_source_cell_unload_count"], 1)
        self.assertEqual(self.result["wp962_destination_cell_load_count"], 1)
        self.assertEqual(self.result["wp962_exterior_cell_load_count"], 2)
        self.assertTrue(self.result["wp962_mapper_object_limit_avoided"])
        self.assertEqual(self.result["cell_enomem_lines"], 0)
        self.assertEqual(self.result["fatal_lines"], 0)
        self.assertNotIn("std::bad_alloc", self.tty)
        self.assertTrue(self.result["wp962_readback_independent_passed"])
        self.assertEqual(self.result["wp962_readback_world_region_nonblack_pixels"], 691198)
        self.assertEqual(
            self.verification["sha256"],
            "600e68d3057e8b4adc3cde775db7f8975ff03647d8798ca735ea67148d71b3b8",
        )
        self.assertEqual(self.result["wp962_post_stream_presented_frame"], 1320)
        self.assertEqual(self.result["wp962_post_stream_frame_world_draws"], 25)

    def test_runner_requires_the_complete_bounded_crossing_gate(self) -> None:
        for token in (
            "$referenceBoundObserved",
            "$destinationRetainedReferences -gt 0",
            "$destinationDeferredReferences -gt 0",
            "$sourceUnloadCount -eq 1",
            "$destinationLoadCount -eq 1",
            "$result.cell_enomem_lines -eq 0",
            "-not $stdBadAllocObserved",
            "-not $fatalDiagnosticObserved",
        ):
            self.assertIn(token, self.runner)

    def test_full_audit_selects_dynamic_reference_residency(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-963")
        self.assertIn("dynamic", self.audit["next_work"]["objective"])
        self.assertIn("hysteresis", self.audit["next_work"]["first_gate"])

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
        self.assertFalse(hardware["wp962_hardware_package_created"])
        self.assertFalse(hardware["wp962_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence", self.adr)
        self.assertIn("No WP962 package was created", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
