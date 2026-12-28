from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_legal_triangle_hardware_wp790 as stage_wp790  # noqa: E402


class StageLegalTriangleHardwareWp790Test(unittest.TestCase):
    def test_exact_native_marker_eboot_is_required(self) -> None:
        self.assertEqual(stage_wp790.EXPECTED_EBOOT_BYTES, 18_562_352)
        self.assertEqual(
            stage_wp790.EXPECTED_EBOOT_SHA256,
            "0f9707f35bd03eaf4f3bb40405b9148112ee9afc0b1cad77ac17706905517230",
        )
        self.assertEqual(stage_wp790.EXPECTED_SOURCE_FILES, 353)

    def test_hardware_endpoint_and_identity_are_exact(self) -> None:
        self.assertEqual(stage_wp790.TES3MP_HARDWARE_HOST, "192.168.7.5")
        self.assertEqual(stage_wp790.TES3MP_HARDWARE_PORT, 25565)
        self.assertIn("tes3mp-host=192.168.7.5", stage_wp790.CONFIG_SUFFIX)
        self.assertNotIn("tes3mp-host=127.0.0.1", stage_wp790.CONFIG_SUFFIX)
        self.assertIn("OpenMW PS3 WP790", stage_wp790.CONFIG_SUFFIX)
        self.assertIn(stage_wp790.CONFIG_MARKER, stage_wp790.CONFIG_SUFFIX)

    def test_legal_fixture_is_reused_exactly(self) -> None:
        self.assertEqual(
            hashlib.sha256(stage_wp790.stage_wp785.FIXTURE_DATA).hexdigest(),
            stage_wp790.stage_wp785.EXPECTED_FIXTURE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(stage_wp790.stage_wp785.TRIANGLE_DATA).hexdigest(),
            stage_wp790.stage_wp785.EXPECTED_TRIANGLE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(stage_wp790.stage_wp785.DDS_DATA).hexdigest(),
            stage_wp790.stage_wp785.EXPECTED_DDS_SHA256,
        )


if __name__ == "__main__":
    unittest.main()
