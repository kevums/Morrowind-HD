from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = (
    ROOT
    / "reports/runtime/wp959-owned-heavy-cell-memory-rpcs3-0021-no-speculative-worldspace-long-grace"
)


class Wp959HeavyTribunalCellMemoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_heavy_cell_memory_rpcs3_wp959.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-heavy-cell-memory-rpcs3-wp959.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp959-ps3-heavy-cell-insertion-memory-trace.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp959-heavy-tribunal-cell-memory.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp959-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.adr = (
            ROOT
            / "docs/adr/0138-avoid-speculative-interior-materialization-on-ps3.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_native_packaged_image_and_owner_only_payload(self) -> None:
        for token in (
            "f45b1ef849e7f17007e45eefea22a28d548243c905323b24fd426580a329d3db",
            "f1427b66a81876ffa2e2e62c87f3ed80c1af55e9fd5e1e6ce24351aaaf6a110a",
            'TARGET_MASTER = "Tribunal.esm"',
            'TARGET_CELL = "Mournhold, Royal Palace: Reception Area"',
            '"interior_worldspace_search_materializes_unloaded_cells": False',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_keeps_product_policies_and_diagnostics_separate(self) -> None:
        for token in (
            "OPENMW_PS3_NPC_SECONDARY_ANIMATION_POLICY",
            "OPENMW_PS3_INTERIOR_CACHE_TRIM",
            "OPENMW_PS3_DOOR_PRELOAD_MEMORY_POLICY",
            "OPENMW_PS3_INTERIOR_WORLDSPACE_SEARCH_POLICY",
            "getAllFromPs3StreamingLookup",
            "OPENMW_PS3_HEAVY_CELL_TELEMETRY",
            "OPENMW_PS3_CELL_LOAD_CALLER_TELEMETRY",
            "OPENMW_PS3_CELL_LOOKUP_CALLER_TELEMETRY",
        ):
            self.assertIn(token, self.overlay)
        self.assertIn("findCell(currentCell, false)", self.overlay)
        self.assertNotIn("#define OPENMW_PS3_HEAVY_CELL_TELEMETRY 1", self.overlay)

    def test_exact_heavy_cell_mitigation_gate_passed(self) -> None:
        self.assertTrue(self.result["wp959_heavy_cell_mitigation_gate_passed"])
        self.assertEqual(self.result["target_master"], "Tribunal.esm")
        self.assertEqual(
            self.result["target_cell"],
            "Mournhold, Royal Palace: Reception Area",
        )
        self.assertEqual(self.result["target_cell_reference_count"], 163)
        self.assertEqual(self.result["scene_insert_memory_trace_lines"], 652)
        self.assertEqual(self.result["scene_insert_memory_exception_events"], 0)
        self.assertFalse(self.result["std_bad_alloc_observed"])
        self.assertEqual(self.result["cell_enomem_lines"], 0)
        self.assertEqual(self.result["portal_fanout_cell_load_count"], 0)
        self.assertTrue(
            self.result["bounded_interior_worldspace_search_fallback_observed"]
        )

    def test_native_world_and_independent_readback_passed_in_rpcs3(self) -> None:
        self.assertTrue(self.result["native_world_active_observed"])
        self.assertEqual(self.result["native_world_present_world_draws"], 725)
        self.assertEqual(self.result["native_world_present_geometry_uploads"], 531)
        self.assertTrue(self.result["native_world_readback_independent_passed"])
        self.assertEqual(self.result["native_world_readback_width"], 1280)
        self.assertEqual(self.result["native_world_readback_height"], 720)
        self.assertEqual(self.result["native_world_readback_nonblack_pixels"], 10779)
        self.assertEqual(
            self.result["native_world_readback_world_region_nonblack_pixels"], 3315
        )

    def test_fallback_precedes_only_post_startup_exterior_load(self) -> None:
        fallback = self.tty.index("OPENMW_PS3_INTERIOR_WORLDSPACE_SEARCH_POLICY")
        wilderness = self.tty.index("cell=Wilderness (0, 0)")
        self.assertLess(fallback, wilderness)
        self.assertNotIn("cell=Norenen-dur, The Teeth that Gnash", self.tty)
        self.assertNotIn("std::bad_alloc", self.tty)
        self.assertEqual(self.result["post_worldspace_fallback_cell_load_count"], 1)
        self.assertEqual(
            self.result["bounded_interior_worldspace_search_checked_cells"], 1
        )

    def test_runner_can_reanalyze_evidence_without_relaunching_rpcs3(self) -> None:
        self.assertIn("[switch] $ReuseEvidence", self.runner)
        self.assertIn("$preWorldspacePolicyCallerMatches", self.runner)
        for script in (
            "run-owned-goty-sdl-subsystem-trace-rpcs3-wp946.ps1",
            "run-owned-goty-sdl-native-display-rpcs3-wp948.ps1",
            "run-owned-goty-parse-options-rpcs3-wp950.ps1",
            "run-owned-goty-direct-default-settings-rpcs3-wp954.ps1",
            "run-owned-goty-graphics-quality-rpcs3-wp957.ps1",
        ):
            self.assertIn(
                "ReuseEvidence",
                (ROOT / "scripts" / script).read_text(encoding="utf-8"),
            )

    def test_report_and_full_audit_keep_product_completion_open(self) -> None:
        self.assertTrue(self.report["rpcs3"]["gate_passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        content = {entry["id"]: entry for entry in self.audit["audit"]}[
            "REQ-CONTENT-GOTY"
        ]
        self.assertEqual(content["result"], "partial")
        self.assertIn(
            "reports/content/wp959-heavy-tribunal-cell-memory.json",
            content["evidence"],
        )
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-960")

    def test_hardware_and_tes3mp_gates_are_not_overstated(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp959_hardware_package_created"])
        self.assertFalse(hardware["wp959_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence", self.adr)
        self.assertIn("No CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
