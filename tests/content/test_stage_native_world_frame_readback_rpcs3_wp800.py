from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_native_world_frame_readback_rpcs3_wp800 as stage_wp800  # noqa: E402


class StageNativeWorldFrameReadbackRpcs3Wp800Test(unittest.TestCase):
    def test_exact_readback_eboot_is_required(self) -> None:
        self.assertEqual(stage_wp800.EXPECTED_EBOOT_BYTES, 18_568_384)
        self.assertEqual(
            stage_wp800.EXPECTED_EBOOT_SHA256,
            "7b8c0b6ae9af2ce8ca9dc211ab3bb5787e8acb1e40bcecbdaf8b1941e3866895",
        )
        self.assertEqual(stage_wp800.EXPECTED_SOURCE_FILES, 353)

    def test_rpc3_identity_preserves_the_lan_endpoint(self) -> None:
        self.assertIn("WP-800", stage_wp800.CONFIG_MARKER)
        self.assertIn("OpenMW PS3 WP800", stage_wp800.CONFIG_SUFFIX)
        self.assertIn("tes3mp-host=192.168.7.5", stage_wp800.CONFIG_SUFFIX)
        self.assertNotIn("OpenMW PS3 WP795", stage_wp800.CONFIG_SUFFIX)

    def test_only_the_diagnostic_stage_enables_readback(self) -> None:
        self.assertEqual(
            stage_wp800.READBACK_SENTINEL_PATH,
            "USRDIR/openmw/wp800-native-world-readback.enabled",
        )
        self.assertEqual(
            hashlib.sha256(stage_wp800.READBACK_SENTINEL_DATA).hexdigest(),
            stage_wp800.READBACK_SENTINEL_SHA256,
        )
        source_sentinel = (
            stage_wp800.DEFAULT_SOURCE_STAGE / stage_wp800.READBACK_SENTINEL_PATH
        )
        self.assertFalse(source_sentinel.exists())

    def test_legal_fixture_remains_exact(self) -> None:
        stage_wp785 = stage_wp800.stage_wp795.stage_wp790.stage_wp785
        self.assertEqual(
            hashlib.sha256(stage_wp785.FIXTURE_DATA).hexdigest(),
            stage_wp785.EXPECTED_FIXTURE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(stage_wp785.TRIANGLE_DATA).hexdigest(),
            stage_wp785.EXPECTED_TRIANGLE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(stage_wp785.DDS_DATA).hexdigest(),
            stage_wp785.EXPECTED_DDS_SHA256,
        )


if __name__ == "__main__":
    unittest.main()
