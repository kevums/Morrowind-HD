from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp929WorldlitForcedFogFragmentContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.fragment = (
            ROOT / "platform/ps3/shader_pack/sources/world_lit.fcg"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_forced_fog_fragment_rpcs3_wp929.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-forced-fog-fragment-rpcs3-wp929.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_sentinel_forces_exact_fog_constants_on_known_triangle(self) -> None:
        self.assertIn("wp929-single-player-world-diagnostic-fog-fragment.enabled", self.bridge)
        self.assertIn("draw.frameState.fogColor = { 0.f, 1.f, 0.f, 1.f }", self.bridge)
        self.assertIn("draw.frameState.fogStart = -1.f", self.bridge)
        self.assertIn("draw.frameState.fogScale = 1.f", self.bridge)
        self.assertIn("SinglePlayerWorldDiagnosticFogFragmentSentinelPath", self.bridge)

    def test_production_fragment_consumes_view_position_and_fog_constants(self) -> None:
        self.assertIn("abs(viewPosition.z)", self.fragment)
        self.assertIn("fogStart", self.fragment)
        self.assertIn("fogScale", self.fragment)
        self.assertIn("lerp(color.xyz, fogColor, fogAmount)", self.fragment)

    def test_stage_replaces_wp907_triangle_sentinel_with_wp929_fog_sentinel(self) -> None:
        self.assertIn("wp907.TRIANGLE_SENTINEL_PATH = FOG_SENTINEL_PATH", self.stage)
        self.assertIn('"expected_production_fragment_color": "green"', self.stage)
        self.assertIn('"ui_textured_fragment_required": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_green_frame_exact_delta_and_native_fog_trace(self) -> None:
        self.assertIn("visible_with_worldlit_forced_fog_fragment", self.runner)
        self.assertIn("forced_fog_green_replaces_magenta_at_exact_triangle", self.runner)
        self.assertIn("fog_start=0xbf800000 fog_scale=0x3f800000", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)


if __name__ == "__main__":
    unittest.main()
