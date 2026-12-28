from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "tools/stage_owned_goty_interior_transition_reclaim_wp1062.py"
RUNNER = ROOT / (
    "scripts/run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1"
)
PACKAGE = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1062.sh"
INHERITED = tuple(
    ROOT / path
    for path in (
        "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
        "scripts/run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
        "scripts/run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
        "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
    )
)


class InteriorTransitionReclaimArtifactContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = STAGE.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8-sig")
        cls.package = PACKAGE.read_text(encoding="utf-8")
        cls.inherited = tuple(
            path.read_text(encoding="utf-8-sig") for path in INHERITED
        )

    def test_stage_changes_only_the_eboot_from_wp1061(self) -> None:
        self.assertIn('"source_work_package": "WP-1061"', self.stage)
        self.assertIn('"source_files": 377', self.stage)
        self.assertIn('"stage_files": 377', self.stage)
        self.assertIn('"only_payload_changes_from_wp1061": [EBOOT_PATH.as_posix()]', self.stage)
        self.assertIn("output_entries != expected_entries", self.stage)

    def test_stage_does_not_suppress_interior_content(self) -> None:
        self.assertIn('"interior_geometry_suppressed": False', self.stage)
        self.assertIn('"interior_textures_suppressed": False', self.stage)
        self.assertIn('"interior_npcs_suppressed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_contract_explicitly_keeps_blank_exterior_gate_open(self) -> None:
        self.assertIn('"known_exterior_world_streaming_complete": False', self.stage)
        self.assertIn(
            '"known_exterior_world_blank_beyond_retained_corridor": True',
            self.stage,
        )
        self.assertIn("wp1062_exterior_world_streaming_complete = $false", self.runner)
        self.assertIn(
            "wp1062_exterior_world_blank_beyond_retained_corridor = $true",
            self.runner,
        )

    def test_runner_inherits_class_choice_and_rejects_memory_failure(self) -> None:
        self.assertIn(
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            self.runner,
        )
        self.assertIn("wp1061_gate_passed", self.runner)
        self.assertIn("wp1061_class_choice_reached", self.runner)
        self.assertIn("wp1055_std_bad_alloc_count -eq 0", self.runner)
        self.assertIn("cell_enomem_lines -eq 0", self.runner)
        self.assertIn("fatal_lines -eq 0", self.runner)

    def test_runner_requires_reclaim_before_the_owned_office_load(self) -> None:
        self.assertIn(
            "destination=Seyda Neen, Census and Excise Office",
            self.runner,
        )
        self.assertIn("$afterAvailable -gt $beforeAvailable", self.runner)
        self.assertIn("$reclaimPrecedesDestinationLoad", self.runner)
        self.assertIn("geometry_residents", self.runner)
        self.assertIn("texture_residents", self.runner)
        self.assertIn("unrefs_flushed", self.runner)

    def test_inherited_runners_accept_the_exact_wp1062_cell_image(self) -> None:
        expected = "035048512143e029573d6f6d93512cdac8b905f2492570a31e84a174a298996c"
        for inherited in self.inherited:
            self.assertIn("WP-1062", inherited)
            self.assertIn(expected, inherited)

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
