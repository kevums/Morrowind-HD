from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1138CloudManualCompositeContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-nativepack-wp1138.sh"
        ).read_text(encoding="utf-8")

    def test_manual_composite_is_release_disabled(self) -> None:
        self.assertIn(
            '"/dev_hdd0/game/OMWP00010/USRDIR/openmw/'
            'wp1138-cloud-manual-composite.enabled"',
            self.backend,
        )
        self.assertIn("wp1138ManualCompositeEnabled", self.backend)
        self.assertIn("&& packet.skyPass == 2;", self.backend)
        self.assertIn("&& mHaveSkyAtmosphereBackground;", self.backend)
        self.assertIn(
            ": (wp1138ManualComposite ? 2.f : 1.f))",
            self.backend,
        )

    def test_shader_reconstructs_source_alpha_over_fog_background(self) -> None:
        self.assertIn(
            "float constantBackgroundComposite = saturate(skyParameters.x - 1.0)",
            self.shader,
        )
        self.assertIn(
            "float3 atmosphereBackground = float3(",
            self.shader,
        )
        self.assertIn(
            "atmosphereBackground, cloudSourceRgb, cloudAlpha);",
            self.shader,
        )
        self.assertIn(
            "clouds = lerp(clouds, float4(constantBackgroundCloudRgb, 1.0),",
            self.shader,
        )

    def test_candidate_disables_only_cloud_hardware_blend(self) -> None:
        self.assertIn(
            "if (wp1138ManualComposite || wp1180GradientComposite\n"
            "            || atmosphereManualFade",
            self.backend,
        )
        self.assertIn("background=atmosphere_pass0", self.backend)
        self.assertIn("fog_horizon_fade=preserved", self.backend)
        self.assertIn("world_depth_occlusion=preserved", self.backend)

    def test_packager_pins_raw_image_and_claim_boundaries(self) -> None:
        self.assertIn(
            'expected_raw_sha256="9d40d9faa297bc1d287e6e3acd68aa0127284f6e886ddbd6d72c9f2fa2d1054c"',
            self.packager,
        )
        self.assertIn('[[ "${opd_size}" == "2805d8" ]]', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE", self.packager)


if __name__ == "__main__":
    unittest.main()
