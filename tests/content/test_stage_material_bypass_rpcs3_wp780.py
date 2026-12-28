from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_material_bypass_rpcs3_wp780 as stage_wp780  # noqa: E402


class StageMaterialBypassRpcs3Wp780Test(unittest.TestCase):
    def test_exact_new_eboot_boundary_is_pinned(self) -> None:
        self.assertEqual(stage_wp780.EXPECTED_EBOOT_BYTES, 18_561_776)
        self.assertEqual(
            stage_wp780.EXPECTED_EBOOT_SHA256,
            "2138f0c8d78ed3de2877b69732e587a73c204e8f436400a31b9b9a469a7a3573",
        )

    def test_wp775_legal_fixture_and_skeleton_are_reused_exactly(self) -> None:
        self.assertEqual(
            hashlib.sha256(stage_wp780.stage_wp775.FIXTURE_DATA).hexdigest(),
            stage_wp780.stage_wp775.EXPECTED_FIXTURE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(stage_wp780.stage_wp775.SKELETON_DATA).hexdigest(),
            stage_wp780.stage_wp775.EXPECTED_SKELETON_SHA256,
        )

    def test_config_changes_only_diagnostic_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "openmw.cfg"
            config.write_text("resources=./resources\n", encoding="utf-8")
            stage_wp780.stage_wp770.append_diagnostic_config(
                config,
                config_suffix=stage_wp780.CONFIG_SUFFIX,
                marker=stage_wp780.CONFIG_MARKER,
            )
            text = config.read_text(encoding="utf-8")
            self.assertIn(stage_wp780.CONFIG_MARKER, text)
            self.assertIn("tes3mp-player-name=OpenMW PS3 WP780", text)
            self.assertIn("start=OpenMW PS3 Diagnostic Cell", text)
            self.assertNotIn("WP775", text)


if __name__ == "__main__":
    unittest.main()
