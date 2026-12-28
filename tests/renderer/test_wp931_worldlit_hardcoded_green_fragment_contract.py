from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp931WorldlitHardcodedGreenFragmentContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.fragment = (
            ROOT / "platform/ps3/rsx/shaders/diagnostic_constant_green.fcg"
        ).read_text(encoding="utf-8")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_worldlit_hardcoded_green_fragment_rpcs3_wp931.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-worldlit-hardcoded-green-fragment-rpcs3-wp931.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_shader_is_hardcoded_green_and_has_no_runtime_constants(self) -> None:
        self.assertIn("float4(0.0, 1.0, 0.0, 1.0)", self.fragment)
        self.assertNotIn("uniform", self.fragment)
        self.assertIn("diagnostic_constant_green.fcg", self.cmake)

    def test_sentinel_keeps_known_triangle_and_selects_green_fragment(self) -> None:
        sentinel = "wp931-single-player-world-diagnostic-hardcoded-green-fragment.enabled"
        self.assertIn(sentinel, self.bridge)
        self.assertIn(sentinel, self.backend)
        self.assertIn("mDiagnosticConstantGreenFragmentProgram", self.backend)
        self.assertIn("mDiagnosticConstantGreenFragmentMicrocodeOffset", self.backend)
        self.assertIn("program=diagnostic_constant_green constants=0", self.backend)

    def test_stage_replaces_wp907_triangle_sentinel_and_records_zero_constants(self) -> None:
        self.assertIn(
            "wp907.TRIANGLE_SENTINEL_PATH = HARDCODED_GREEN_SENTINEL_PATH",
            self.stage,
        )
        self.assertIn('"expected_fragment_color": "green"', self.stage)
        self.assertIn('"fragment_runtime_constants_required": 0', self.stage)
        self.assertIn('"production_worldlit_fragment_selected": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_runner_requires_green_exact_delta_and_binding_trace(self) -> None:
        self.assertIn("visible_with_hardcoded_green_fragment", self.runner)
        self.assertIn(
            "hardcoded_green_replaces_magenta_at_exact_triangle", self.runner
        )
        self.assertIn("program=diagnostic_constant_green constants=0", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)


if __name__ == "__main__":
    unittest.main()
