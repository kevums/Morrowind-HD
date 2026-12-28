from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "tools/stage_owned_goty_canonical_class_choice_wp1061.py"
RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"
)
PACKAGE = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1061.sh"
TRAVERSAL_RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
)
SELECTION_RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1"
)
CACHE_RUNNER = ROOT / (
    "scripts/run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1"
)


class CanonicalClassChoiceArtifactContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = STAGE.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8-sig")
        cls.package = PACKAGE.read_text(encoding="utf-8")
        cls.traversal = TRAVERSAL_RUNNER.read_text(encoding="utf-8-sig")
        cls.selection = SELECTION_RUNNER.read_text(encoding="utf-8-sig")
        cls.cache = CACHE_RUNNER.read_text(encoding="utf-8-sig")

    def test_stage_derives_only_eboot_and_sentinel_from_wp1060(self) -> None:
        self.assertIn('"source_work_package": "WP-1060"', self.stage)
        self.assertIn('"stage_files": 377', self.stage)
        self.assertIn("only_payload_changes_from_wp1060", self.stage)
        self.assertIn("output_entries != expected_entries", self.stage)
        self.assertIn("owner_content_linked_not_copied", self.stage)

    def test_stage_pins_the_owned_morrowind_script_source(self) -> None:
        self.assertIn("MORROWIND_ESM_SHA256", self.stage)
        self.assertIn(
            "5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647",
            self.stage,
        )
        self.assertIn('"expected_customs_door_ref_id": "chargen customs door"', self.stage)
        self.assertIn('"expected_class_npc_ref_id": "chargen class"', self.stage)
        self.assertIn('"expected_terminal_gui_mode": "GM_Class"', self.stage)

    def test_stage_is_single_player_and_nonphysical(self) -> None:
        self.assertIn('source_result["explicit_session_selector"] == "single-player"', self.stage)
        self.assertIn('not source_result["network_layer_expected"]', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"physical_ps3_evidence": False', self.stage)

    def test_runner_inherits_race_and_cache_gates(self) -> None:
        self.assertIn(
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            self.runner,
        )
        for gate in (
            "wp1060_gate_passed",
            "wp1059_gate_passed",
            "wp1057_dock_collision_continuity",
            "wp1059_race_selected",
            "cell_enomem_lines",
            "fatal_lines",
        ):
            self.assertIn(gate, self.runner)

    def test_runner_requires_real_door_office_and_authored_class_menu(self) -> None:
        for evidence in (
            "id=chargen customs door actor=0 collision_skeleton=0",
            "stage=customs_door_press",
            "teleport=1",
            "stage=census_office_reached",
            "Seyda Neen, Census and Excise Office",
            "stage=class_npc_trigger_hold",
            "stage=class_choice_visible creation_stage=2",
            "wp1061_class_selected = $false",
        ):
            self.assertIn(evidence, self.runner)

    def test_inherited_runners_accept_exact_wp1061_identity(self) -> None:
        expected = "1060155fca9cfa126d216105b5951278bb0a78967a3ebe483ab06f2d2e50e687"
        for inherited in (self.traversal, self.selection, self.cache):
            self.assertIn(expected, inherited)
            self.assertIn("WP-1061", inherited)
        self.assertIn("residents=20", self.traversal)
        self.assertIn("$expectedClassVisibleCount", self.selection)

    def test_cell_pipeline_is_complete(self) -> None:
        for command in (
            "ppu-strip",
            "sprxlinker",
            "verify_ps3_linked_elf_import_table.py",
            "make_self_npdrm",
        ):
            self.assertIn(command, self.package)


if __name__ == "__main__":
    unittest.main()
