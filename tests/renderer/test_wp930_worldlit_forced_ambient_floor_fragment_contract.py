from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp930WorldlitForcedAmbientFloorFragmentContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.fragment = (
            ROOT / "platform/ps3/shader_pack/sources/world_lit.fcg"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_forced_ambient_floor_fragment_rpcs3_wp930.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-forced-ambient-floor-fragment-rpcs3-wp930.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_sentinel_keeps_known_triangle_and_forces_only_fragment_floor(self) -> None:
        sentinel = "wp930-single-player-world-diagnostic-ambient-floor-fragment.enabled"
        self.assertIn(sentinel, self.bridge)
        self.assertIn(sentinel, self.backend)
        self.assertIn("DiagnosticAmbientFloor[4]", self.backend)
        self.assertIn("{ 0.f, 1.f, 0.f, 1.f }", self.backend)

    def test_production_fragment_maxes_vertex_lighting_with_ambient_floor(self) -> None:
        self.assertIn("max(lighting.xyz, ambientFloor)", self.fragment)
        self.assertIn("diffuse.xyz * effectiveLighting", self.fragment)

    def test_stage_replaces_wp907_triangle_sentinel_and_excludes_ui_override(self) -> None:
        self.assertIn(
            "wp907.TRIANGLE_SENTINEL_PATH = AMBIENT_FLOOR_SENTINEL_PATH",
            self.stage,
        )
        self.assertIn('"expected_production_fragment_color": "white"', self.stage)
        self.assertIn('"texcoord1_dependency": False', self.stage)
        self.assertIn('"ui_textured_fragment_required": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_white_exact_delta_and_constant_trace(self) -> None:
        self.assertIn(
            "visible_with_worldlit_forced_ambient_floor_fragment", self.runner
        )
        self.assertIn(
            "forced_ambient_floor_white_replaces_magenta_at_exact_triangle",
            self.runner,
        )
        self.assertIn("texcoord1_dependency=0", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)


if __name__ == "__main__":
    unittest.main()
