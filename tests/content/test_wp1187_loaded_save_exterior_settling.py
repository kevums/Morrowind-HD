from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp1187-ps3-loaded-save-exterior-settling.patch"
APPLIER = ROOT / "scripts/apply-openmw-loaded-save-exterior-settling-wp1187.sh"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1187.sh"
STAGER = ROOT / "scripts/stage-loaded-save-distant-natural-rpcs3-wp1187.ps1"
RUNNER = ROOT / "scripts/run-loaded-save-distant-natural-rpcs3-wp1187.ps1"
BASE_RUNNER = ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1"
LOAD_HELPER = ROOT / "scripts/wp1187-vgamepad-load-feedback.py"


class LoadedSaveExteriorSettlingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")
        cls.applier = APPLIER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.base_runner = BASE_RUNNER.read_text(encoding="utf-8")
        cls.load_helper = LOAD_HELPER.read_text(encoding="utf-8")

    def test_load_lifecycle_rearms_after_scene_clear(self) -> None:
        for token in (
            "StateManager::loadGame",
            "armPs3LoadedSaveExteriorSettling",
            "mPs3StationaryLocalSettlingArmed = true",
            "mPs3ExteriorResidencyElapsed = 1.0F",
            "mPs3ExteriorResidencyPositionInitialized = false",
            "OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING",
            "schema=2 armed=1 source=load_game",
        ):
            self.assertIn(token, self.patch)

    def test_new_game_and_chargen_paths_remain_untouched(self) -> None:
        self.assertNotIn("startNewGame", self.patch)
        self.assertNotIn("sCharGenState", self.patch)
        self.assertNotIn("mPs3ChargenWorldSuspended = false", self.patch)

    def test_applier_is_idempotent_and_checks_marker(self) -> None:
        self.assertIn("apply --reverse --check", self.applier)
        self.assertIn("apply --check", self.applier)
        self.assertIn("OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING", self.applier)

    def test_packager_guards_shape_and_parked_work(self) -> None:
        for token in (
            'expected_control_sha256="5cdf5c256dd38fd6e7ddea412d4a6f6c62880fc7458a4df47735b37f9e54d49a"',
            'expected_raw_sha256="fb204879b350f2ba45c71b86781beee260895c07d41cce169c230dca0388acac"',
            '[[ "${opd_size}" == "280728" ]]',
            "OPENMW_PS3_WP1187_LOADED_SAVE_EXTERIOR_SETTLING",
            "OPENMW_PS3_WP1183",
            "verify_ps3_linked_elf_import_table.py",
        ):
            self.assertIn(token, self.packager)

    def test_stage_pairs_fix_with_current_natural_control_route(self) -> None:
        for token in (
            "stage-current-renderer-distant-natural-rpcs3-wp1186.ps1",
            "WP-1187-LOADED-SAVE-DISTANT-NATURAL",
            "loaded_save_exterior_settling_required = $true",
            "load_lifecycle_arm_required = $true",
            "new_game_arm_allowed = $false",
            "wp1120_natural_control_required = $true",
            "opd_size_hex = '280728'",
            "parked_wp1183_included = $false",
            "production_policy_promoted = $false",
        ):
            self.assertIn(token, self.stager)

    def test_load_helper_keeps_seeded_load_focus(self) -> None:
        self.assertIn("focused_load_then_autosave", self.load_helper)
        self.assertNotIn("XUSB_GAMEPAD_DPAD_UP", self.load_helper)
        self.assertEqual(self.load_helper.count("XUSB_GAMEPAD_A"), 2)

    def test_runner_requires_an_explicit_active_pad_profile(self) -> None:
        self.assertIn("[string] $PadProfile = 'Default'", self.runner)
        self.assertIn("'-PadProfile', $PadProfile", self.runner)
        self.assertIn("active_input_configurations.yml", self.base_runner)
        self.assertIn("RPCS3 global pad profile is not active", self.base_runner)


if __name__ == "__main__":
    unittest.main()
