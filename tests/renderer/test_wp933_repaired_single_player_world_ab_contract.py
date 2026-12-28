from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp933RepairedSinglePlayerWorldAbContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_repaired_ab_rpcs3_wp933.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-repaired-ab-rpcs3-wp933.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.verifier = (
            ROOT
            / "tools/verify_single_player_world_repaired_frames_wp933.py"
        ).read_text(encoding="utf-8")

    def test_stage_locks_the_repaired_wp932_image(self) -> None:
        digest = "ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf"
        self.assertIn(digest, self.stage)
        self.assertIn(digest, self.runner)
        self.assertIn('"source_checkpoint": "1ffbf0c"', self.stage)
        self.assertIn("wp933_exact_eboot_passed", self.runner)

    def test_stage_has_only_infrastructure_and_ab_sentinels(self) -> None:
        self.assertIn("EXPECTED_ENABLED_SENTINELS", self.stage)
        self.assertIn("wp903-single-player-world-ab.enabled", self.stage)
        for work_package in range(904, 933):
            self.assertNotIn(f'"wp{work_package}-', self.stage)
        self.assertIn('"diagnostic_draw_or_shader_sentinel_present": False', self.stage)

    def test_runtime_uses_the_repaired_production_constant_path(self) -> None:
        self.assertIn("patchFragmentConstant", self.backend)
        self.assertIn('__asm__ volatile("sync"', self.backend)
        self.assertNotIn("rsxSetFragmentProgramParameter", self.backend)
        self.assertIn("repaired_fragment_constant_path", self.runner)

    def test_runner_requires_the_ordinary_wp903_visibility_protocol(self) -> None:
        self.assertIn("wp903_capture_controls_passed", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible", self.runner)
        self.assertIn("wp933_diagnostic_draw_or_shader_sentinel_present", self.runner)
        self.assertIn("physical_ps3_evidence", self.runner)
        self.assertIn("wp933_gate_passed", self.runner)

    def test_scene_filling_difference_is_allowed_only_with_external_controls(self) -> None:
        self.assertIn("scene_filling_world_difference_allowed", self.verifier)
        self.assertIn("capture_controls_required_externally", self.verifier)
        self.assertIn("single_player_world_identity_stable", self.runner)
        self.assertIn("single_player_world_draw_controls_passed", self.runner)
        self.assertIn("single_player_world_ab_result_passed", self.runner)


if __name__ == "__main__":
    unittest.main()
