from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
TOOL = ROOT / "tools/stage_owned_goty_canonical_race_selection_wp1059.py"
RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1"
)
BASE_RUNNER = ROOT / (
    "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
)
SENTINEL = Path("USRDIR/openmw/wp1059-canonical-race-selection.enabled")


def load_tool():
    spec = importlib.util.spec_from_file_location("stage_wp1059", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CanonicalRaceSelectionContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_tool()
        cls.source = TOOL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.base_runner = BASE_RUNNER.read_text(encoding="utf-8")

    def test_stage_derives_from_collision_safe_wp1055_v27(self) -> None:
        self.assertIn(
            "wp1055-owned-goty-canonical-race-traversal-rpcs3-v27",
            self.source,
        )
        self.assertIn("ACCEPTED_COLLISION_RESULT_SHA256", self.source)
        self.assertIn('accepted["wp1057_dock_collision_continuity"]', self.source)
        self.assertIn('accepted["wp1057_terminal_player_z"] >= 50.0', self.source)

    def test_stage_adds_only_new_eboot_and_one_sentinel(self) -> None:
        self.assertEqual(self.module.SELECTION_SENTINEL, SENTINEL)
        self.assertIn("stage_files != 375", self.source)
        self.assertIn('"only_payload_changes_from_wp1055"', self.source)
        self.assertIn("EBOOT_PATH.as_posix()", self.source)
        self.assertIn("SELECTION_SENTINEL.as_posix()", self.source)

    def test_stage_pins_the_cell_image(self) -> None:
        self.assertEqual(
            self.module.RAW_OPENMW_SHA256,
            "38b0b7a1c8f3a78aeb651fba4d3f2651dc5de0b496283fae296962aae4cb6f52",
        )
        self.assertEqual(
            self.module.LINKED_ELF_SHA256,
            "3e51ed3d3a9b13a1d0fdaac85682c4b4f2bd6686a00aa946cec278026d0ed153",
        )
        self.assertEqual(
            self.module.EBOOT_SHA256,
            "1c499adc41195efbdbb32ff62f8677a587191e01c963cb9e96855cd081b16260",
        )
        self.assertIn('"linked_imports": 640', self.source)

    def test_base_runner_accepts_the_strict_wp1059_extension(self) -> None:
        self.assertIn("$wp1059StageMatched", self.base_runner)
        self.assertIn("$expectedEbootSha256", self.base_runner)
        self.assertIn("inherited_collision_result_sha256", self.base_runner)

    def test_runner_requires_real_button_and_engine_transition(self) -> None:
        for token in (
            "stage=accept_press route=sdl_controller_button",
            "stage=accept_release route=sdl_controller_button",
            "stage=race_committed_world_resumed",
            "stage=race_stage_advanced",
            "next_mode=world",
            "collision_skeleton_preserved",
            "OPENMW_PS3_WP1059_RACE_SELECTION_COMPLETE",
            "$raceIdentityMatched",
            "$orderedStages",
        ):
            self.assertIn(token, self.runner)

    def test_runner_stops_claim_after_race_commit(self) -> None:
        self.assertIn("wp1059_race_selected", self.runner)
        self.assertIn("wp1059_class_choice_reached", self.runner)
        self.assertIn("wp1059_class_selected = $false", self.runner)
        self.assertIn(
            "wp1059_character_creation_completion_claimed = $false",
            self.runner,
        )
        self.assertIn("physical_ps3_evidence = $false", self.runner)

    def test_stage_and_runner_exclude_tes3mp_and_hardware_claims(self) -> None:
        for token in (
            '"rpcs3_only": True',
            '"physical_hardware_target": False',
            '"physical_ps3_evidence": False',
            '"tes3mp_specific_work_parked": True',
        ):
            self.assertIn(token, self.source)
        self.assertIn("wp1059_tes3mp_implementation_in_scope = $false", self.runner)

    def test_stage_and_runner_require_low_memory_cloud_throttling(self) -> None:
        for token in (
            '"low_memory_cloud_suppression_enabled": True',
            '"low_memory_cloud_floor_bytes": 2 * 1024 * 1024',
            '"cloud_texture_allocation_bytes": 1024 * 1024',
            '"repeated_cloud_allocation_attempt_prevented": True',
        ):
            self.assertIn(token, self.source)
        self.assertIn("OPENMW_PS3_LOW_MEMORY_CLOUD_POLICY", self.runner)
        self.assertIn("cell_enomem_lines -eq 0", self.runner)


if __name__ == "__main__":
    unittest.main()
