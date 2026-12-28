from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1141AtmosphereFadeReleaseContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-nativepack-wp1141.sh"
        ).read_text(encoding="utf-8")

    def test_pass_zero_uses_release_fade_without_sentinel(self) -> None:
        self.assertNotIn("Wp1139AtmosphereManualFadeSentinelPath", self.backend)
        self.assertIn("const bool atmosphereManualFade = packet.skyPass == 0;", self.backend)
        self.assertIn("if (atmosphereManualFade)\n            skyMode = -1.f;", self.backend)
        self.assertIn("WP1141_ATMOSPHERE_FADE_RELEASE", self.backend)
        self.assertIn("release_default=1", self.backend)

    def test_shader_normalizes_zero_emission_alpha(self) -> None:
        self.assertIn("float atmosphereAlpha = passColor.a;", self.shader)
        self.assertIn(
            "fogColor.xyz, materialEmission.xyz, atmosphereAlpha);",
            self.shader,
        )
        self.assertIn("float4(fadedAtmosphereRgb, 1.0)", self.shader)
        self.assertNotIn("materialEmission.a * passColor.a", self.shader)

    def test_depth_and_cloud_boundaries_remain_independent(self) -> None:
        self.assertIn("world_depth_occlusion=preserved", self.backend)
        self.assertIn("wp1138ManualCompositeEnabled && packet.skyPass == 2", self.backend)
        self.assertIn(
            "wp1138ManualComposite || wp1180GradientComposite", self.backend
        )
        self.assertIn("|| atmosphereManualFade", self.backend)

    def test_packager_pins_normalized_release_image(self) -> None:
        self.assertIn(
            'expected_raw_sha256="e3ad5ae64e4b1c9bafd81e6f190d108bc0ac3e2b328f0613185f6077c2d792aa"',
            self.packager,
        )
        self.assertIn('[[ "${opd_size}" == "2805d8" ]]', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE", self.packager)
        self.assertIn("rejected WP1140 marker", self.packager)


if __name__ == "__main__":
    unittest.main()
