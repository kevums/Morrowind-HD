from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1139AtmosphereManualFadeContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-nativepack-wp1139.sh"
        ).read_text(encoding="utf-8")

    def test_historical_candidate_stage_is_release_disabled(self) -> None:
        stage_source = (
            ROOT / "tools/stage_owned_base_morrowind_atmosphere_manual_fade_wp1139.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'SENTINEL = Path("USRDIR/openmw/wp1139-atmosphere-manual-fade.enabled")',
            stage_source,
        )
        self.assertIn('"release_behavior_promoted": False', stage_source)

    def test_shader_composes_atmosphere_over_fog_with_vertex_alpha(self) -> None:
        self.assertIn(
            "float manualAtmosphereFade = saturate(-skyParameters.x);",
            self.shader,
        )
        self.assertIn(
            "float atmosphereAlpha = passColor.a;",
            self.shader,
        )
        self.assertIn("float4(fadedAtmosphereRgb, 1.0)", self.shader)

    def test_candidate_preserves_depth_and_disables_hardware_blend(self) -> None:
        self.assertIn(
            "wp1138ManualComposite || wp1180GradientComposite",
            self.backend,
        )
        self.assertIn("|| atmosphereManualFade", self.backend)
        self.assertIn("background=fog_clear", self.backend)
        self.assertIn("alpha=pass_color emission_alpha=normalized_one", self.backend)
        self.assertIn("world_depth_occlusion=preserved", self.backend)

    def test_packager_pins_single_player_image(self) -> None:
        self.assertIn(
            'expected_raw_sha256="c092fb6e693a46ef3721dd3df167009eca06e9efe53092b0a522ae432bc4b005"',
            self.packager,
        )
        self.assertIn('[[ "${opd_size}" == "2805d8" ]]', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("OPENMW_PS3_WP1139_ATMOSPHERE_MANUAL_FADE", self.packager)


if __name__ == "__main__":
    unittest.main()
