from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp960-owned-expansion-save-reload-rpcs3-0009"


class Wp960ExpansionSaveReloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_expansion_save_reload_rpcs3_wp960.py"
        ).read_text(encoding="utf-8")
        cls.base_stager = (
            ROOT / "tools/stage_owned_goty_adopted_video_handoff_rpcs3_wp938.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-expansion-save-reload-rpcs3-wp960.ps1"
        ).read_text(encoding="utf-8")
        cls.wp959_runner = (
            ROOT / "scripts/run-owned-goty-heavy-cell-memory-rpcs3-wp959.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp960-ps3-expansion-save-reload.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp960-expansion-save-reload.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp960-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.adr = (
            ROOT / "docs/adr/0139-bound-ps3-expansion-save-reload-memory.md"
        ).read_text(encoding="utf-8")

    def test_stage_locks_representative_owner_only_image(self) -> None:
        for token in (
            "0f081b029a7c486e2bc6a9a1bbcedcac82a90f2313444eb38ce56eca17d7153d",
            "5df1225845d6e42992386e03b10da3d4caee1df44dd3ed604434a4d596cb8d9f",
            'INITIAL_CELL = "Unknown Shipwreck, Cabin"',
            'TARGET_MASTER = "Tribunal.esm"',
            'TARGET_CELL = "Mournhold Temple"',
            'TRANSITION_SCRIPT_CONTENT = b\'coc "Mournhold Temple"\\n\'',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)
        self.assertIn(
            'if path.suffix.casefold() == ".enabled"', self.base_stager
        )

    def test_overlay_contains_endian_light_and_memory_fixes(self) -> None:
        for token in (
            "toLittleEndianInplace",
            "mLightCollectionGeneration",
            "OPENMW_PS3_SAVE_SCREENSHOT_POLICY",
            "OPENMW_PS3_GLOBAL_MAP_RESTORE_POLICY",
            "OPENMW_PS3_SAVE_LOAD_DEFER_POLICY",
            "OPENMW_PS3_SAVE_LOAD_MEMORY",
            "OPENMW_PS3_WP960_EXPANSION_SAVE_RELOAD",
        ):
            self.assertIn(token, self.overlay)
        self.assertIn("wp960-expansion-save-reload.enabled", self.overlay)
        self.assertIn("if (!enabled)", self.overlay)

    def test_exact_transition_save_and_reload_gate_passed(self) -> None:
        self.assertTrue(self.result["wp960_gate_passed"])
        self.assertEqual(self.result["wp960_initial_cell"], "Unknown Shipwreck, Cabin")
        self.assertEqual(self.result["wp960_target_cell"], "Mournhold Temple")
        self.assertEqual(
            self.result["wp960_marker_stage_sequence"],
            "transition_requested,transition_complete,save_requested,save_complete,"
            "reload_requested,reload_complete",
        )
        self.assertEqual(self.result["wp960_initial_cell_load_count"], 1)
        self.assertEqual(self.result["wp960_target_cell_load_count"], 2)
        self.assertEqual(self.result["wp960_save_bytes"], 34974)
        self.assertEqual(self.result["wp960_reload_requested_frame"], 165)
        self.assertEqual(self.result["wp960_reload_complete_frame"], 166)
        self.assertTrue(self.result["wp960_exact_save_load_observed"])

    def test_representative_run_used_full_optional_paths(self) -> None:
        self.assertIn(
            "OPENMW_PS3_SAVE_SCREENSHOT_POLICY schema=1 result=0 "
            "available=14196736 reserve=8388608 skip=0",
            self.tty,
        )
        self.assertIn(
            "OPENMW_PS3_SAVE_LOAD_DEFER_POLICY schema=1 result=0 "
            "available=11706368 reserve=8388608 defer=0",
            self.tty,
        )
        self.assertIn(
            "OPENMW_PS3_GLOBAL_MAP_RESTORE_POLICY schema=1 result=0 "
            "available=11706368 reserve=8388608 skip_image=0",
            self.tty,
        )
        self.assertNotIn("std::bad_alloc", self.tty)
        self.assertEqual(self.result["cell_enomem_lines"], 0)
        self.assertEqual(self.result["fatal_lines"], 0)

    def test_native_world_and_independent_readback_passed_in_rpcs3(self) -> None:
        self.assertTrue(self.result["native_world_active_observed"])
        self.assertEqual(self.result["native_world_present_world_draws"], 27)
        self.assertEqual(self.result["native_world_present_geometry_uploads"], 355)
        self.assertTrue(self.result["native_world_readback_independent_passed"])
        self.assertEqual(self.result["native_world_readback_width"], 1280)
        self.assertEqual(self.result["native_world_readback_height"], 720)
        self.assertEqual(self.result["native_world_readback_nonblack_pixels"], 6761)
        self.assertEqual(
            self.result["native_world_readback_image_sha256"],
            "2339b423c903c1ddac92b5b456143fc36232259f81fe1ed0c6a1d27bfc3d9a76",
        )

    def test_runner_can_reanalyze_without_relaunching_rpcs3(self) -> None:
        self.assertIn("[switch] $ReuseEvidence", self.runner)
        self.assertIn("run-owned-goty-graphics-quality-rpcs3-wp957.ps1", self.runner)
        self.assertIn("-not $stdBadAllocObserved", self.runner)
        self.assertIn("$stage.transition_script_content", self.runner)
        self.assertIn(
            "[string] $ExpectedStageWorkPackage = 'WP-959'", self.wp959_runner
        )
        self.assertIn("$targetWindowStart", self.wp959_runner)

    def test_report_and_full_audit_keep_completion_open(self) -> None:
        self.assertTrue(self.report["rpcs3"]["gate_passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        content = {entry["id"]: entry for entry in self.audit["audit"]}[
            "REQ-CONTENT-GOTY"
        ]
        self.assertEqual(content["result"], "partial")
        self.assertIn(
            "reports/content/wp960-expansion-save-reload.json",
            content["evidence"],
        )
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-961")
        self.assertIn("door", self.audit["next_work"]["objective"])

    def test_physical_and_tes3mp_gates_are_not_overstated(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp960_hardware_package_created"])
        self.assertFalse(hardware["wp960_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("RPCS3 is implementation evidence", self.adr)
        self.assertIn("No CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
