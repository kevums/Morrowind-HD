from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1140AtmosphereFadeReleaseContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-nativepack-wp1140.sh"
        ).read_text(encoding="utf-8")

    def test_historical_release_candidate_is_pinned(self) -> None:
        self.assertIn("OPENMW_PS3_WP1140_ATMOSPHERE_FADE_RELEASE", self.packager)
        self.assertIn("wp1140-atmosphere-fade-release-nativepack-v1", self.packager)

    def test_current_source_does_not_retain_rejected_exact_alpha(self) -> None:
        self.assertNotIn(
            "float atmosphereAlpha = materialEmission.a * passColor.a;",
            self.shader,
        )

    def test_depth_and_cloud_boundaries_remain_independent(self) -> None:
        self.assertIn("world_depth_occlusion=preserved", self.backend)
        self.assertIn("wp1138ManualCompositeEnabled && packet.skyPass == 2", self.backend)
        self.assertIn(
            "wp1138ManualComposite || wp1180GradientComposite", self.backend
        )
        self.assertIn("|| atmosphereManualFade", self.backend)

    def test_packager_pins_release_image_and_removes_enable_sentinel(self) -> None:
        self.assertIn(
            'expected_raw_sha256="b77a04ab9cf4a5167885bc520321cbf51be86d1246150317cd071c83012a0bdf"',
            self.packager,
        )
        self.assertIn('[[ "${opd_size}" == "2805d8" ]]', self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("OPENMW_PS3_WP1140_ATMOSPHERE_FADE_RELEASE", self.packager)
        self.assertIn("still contains the WP1139 enable sentinel", self.packager)


if __name__ == "__main__":
    unittest.main()
