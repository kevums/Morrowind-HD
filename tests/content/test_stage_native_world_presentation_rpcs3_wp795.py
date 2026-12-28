from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_native_world_presentation_rpcs3_wp795 as stage_wp795  # noqa: E402


class StageNativeWorldPresentationRpcs3Wp795Test(unittest.TestCase):
    def test_exact_presentation_trace_eboot_is_required(self) -> None:
        self.assertEqual(stage_wp795.EXPECTED_EBOOT_BYTES, 18_564_224)
        self.assertEqual(
            stage_wp795.EXPECTED_EBOOT_SHA256,
            "005ceea02797c726ff46c4a859759d73106d69eea4cc076686dc7fcbb50a305b",
        )
        self.assertEqual(stage_wp795.EXPECTED_SOURCE_FILES, 353)

    def test_rpc3_identity_preserves_the_lan_endpoint(self) -> None:
        self.assertIn("WP-795", stage_wp795.CONFIG_MARKER)
        self.assertIn("OpenMW PS3 WP795", stage_wp795.CONFIG_SUFFIX)
        self.assertIn("tes3mp-host=192.168.7.5", stage_wp795.CONFIG_SUFFIX)
        self.assertNotIn("OpenMW PS3 WP790", stage_wp795.CONFIG_SUFFIX)

    def test_legal_fixture_remains_exact(self) -> None:
        stage_wp785 = stage_wp795.stage_wp790.stage_wp785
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
