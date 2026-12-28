from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import create_minimal_omwgame  # noqa: E402
import create_minimal_nif_skeleton  # noqa: E402
import stage_empty_cell_rpcs3_wp775 as stage_wp775  # noqa: E402


class StageEmptyCellRpcs3Wp775Test(unittest.TestCase):
    def test_fixture_is_deterministic_empty_interior(self) -> None:
        parsed = create_minimal_omwgame.parse_minimal_omwgame(
            stage_wp775.FIXTURE_DATA
        )
        self.assertEqual(parsed.records, 81)
        self.assertEqual(parsed.magic_effect_indices, (3, 45))
        self.assertEqual(
            parsed.cell_name, create_minimal_omwgame.DIAGNOSTIC_CELL_NAME
        )
        self.assertEqual(len(stage_wp775.FIXTURE_DATA), 5207)
        self.assertEqual(
            hashlib.sha256(stage_wp775.FIXTURE_DATA).hexdigest(),
            stage_wp775.EXPECTED_FIXTURE_SHA256,
        )
        self.assertNotIn(b"FRMR", stage_wp775.FIXTURE_DATA)

    def test_skeleton_is_geometry_free_and_self_parsing(self) -> None:
        parsed = create_minimal_nif_skeleton.parse_minimal_nif_skeleton(
            stage_wp775.SKELETON_DATA
        )
        self.assertEqual(parsed.root_name, "Bip01")
        self.assertNotIn(b"NiTriShape", stage_wp775.SKELETON_DATA)

    def test_config_selects_bypass_start_cell_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "openmw.cfg"
            config.write_text("resources=./resources\r\n", encoding="utf-8")
            stage_wp775.stage_wp770.append_diagnostic_config(
                config,
                config_suffix=stage_wp775.CONFIG_SUFFIX,
                marker=stage_wp775.CONFIG_MARKER,
            )
            text = config.read_text(encoding="utf-8")
            self.assertIn(
                f"start={create_minimal_omwgame.DIAGNOSTIC_CELL_NAME}\n", text
            )
            self.assertIn("skip-menu=true\n", text)
            self.assertIn("new-game=false\n", text)
            self.assertNotIn("WP-770", text)
            with self.assertRaisesRegex(ValueError, "already present"):
                stage_wp775.stage_wp770.append_diagnostic_config(
                    config,
                    config_suffix=stage_wp775.CONFIG_SUFFIX,
                    marker=stage_wp775.CONFIG_MARKER,
                )


if __name__ == "__main__":
    unittest.main()
