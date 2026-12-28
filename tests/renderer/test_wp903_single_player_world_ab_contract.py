from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp903SinglePlayerWorldAbContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx_header = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-single-player-world-ab-rpcs3-wp903.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT / "tools/stage_owned_goty_single_player_world_ab_rpcs3_wp903.py"
        ).read_text(encoding="utf-8")

    def test_osg_bridge_suppresses_only_opted_in_worldlit_draws(self) -> None:
        self.assertIn("wp903-single-player-world-ab.enabled", self.world)
        self.assertIn("wp903_single_player_world_suppress.request", self.world)
        self.assertIn("mSinglePlayerWorldAbEnabled", self.world)
        self.assertIn("permutation.id == ShaderPack::ProgramId::WorldLit", self.world)
        self.assertIn("mSuppressSinglePlayerWorld", self.world)
        self.assertIn("singlePlayerWorldDrawsSuppressed()", self.world)
        self.assertIn("SinglePlayerWorldStableFramesRequired", self.world)
        self.assertIn("phase=suppressed", self.world)

    def test_rsx_captures_adjacent_present_and_suppressed_frames(self) -> None:
        self.assertIn("mSinglePlayerWorldAbRequested", self.rsx_header)
        self.assertIn("SinglePlayerWorldReadyMarkerPath", self.rsx)
        self.assertIn("SinglePlayerWorldPresentImagePath", self.rsx)
        self.assertIn("SinglePlayerWorldAbsentImagePath", self.rsx)
        self.assertIn("suppress_removed=%u", self.rsx)
        self.assertIn("mSinglePlayerWorldAbRequested", self.rsx)

    def test_runner_requires_single_player_and_visible_owner_world(self) -> None:
        self.assertIn("'-ExpectedSessionMode', 'SinglePlayer'", self.runner)
        self.assertIn("single_player_skipped_network", self.runner)
        self.assertIn("single_player_world_identity_stable", self.runner)
        self.assertIn("single_player_world_suppressed_draws", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible", self.runner)
        self.assertIn("fatal_lines", self.runner)

    def test_stage_is_owner_only_single_player_emulator_evidence(self) -> None:
        self.assertIn("create_free_source(\n            source_stage, source_entries, eboot, free_source, True", self.stage)
        self.assertIn("wp903-single-player-world-ab.enabled", self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"owner_source_paths_included": False', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"distributable": False', self.stage)


if __name__ == "__main__":
    unittest.main()
