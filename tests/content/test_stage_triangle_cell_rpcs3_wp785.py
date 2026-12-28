from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_triangle_cell_rpcs3_wp785 as stage_wp785  # noqa: E402


class StageTriangleCellRpcs3Wp785Test(unittest.TestCase):
    def test_exact_wp785_native_world_eboot_is_required(self) -> None:
        self.assertEqual(
            stage_wp785.EXPECTED_EBOOT_SHA256,
            "9ca3615aa449eddc2d8343de6cb619d9c2873569734bb80d3a974ab50dd60fdd",
        )
        self.assertEqual(stage_wp785.EXPECTED_EBOOT_BYTES, 18_562_832)
        self.assertEqual(stage_wp785.EXPECTED_SOURCE_FILES, 353)

    def test_triangle_cell_fixture_is_exact(self) -> None:
        self.assertEqual(len(stage_wp785.FIXTURE_DATA), 5355)
        self.assertEqual(
            hashlib.sha256(stage_wp785.FIXTURE_DATA).hexdigest(),
            stage_wp785.EXPECTED_FIXTURE_SHA256,
        )
        parsed = (
            stage_wp785.stage_wp780.stage_wp775.create_minimal_omwgame.parse_minimal_omwgame(
                stage_wp785.FIXTURE_DATA
            )
        )
        self.assertEqual(parsed.records, 82)
        self.assertEqual(parsed.cell_reference_count, 1)
        self.assertEqual(parsed.static_id, "openmw_ps3_triangle")

    def test_triangle_nif_is_exact_and_self_parsing(self) -> None:
        self.assertEqual(len(stage_wp785.TRIANGLE_DATA), 582)
        self.assertEqual(
            hashlib.sha256(stage_wp785.TRIANGLE_DATA).hexdigest(),
            stage_wp785.EXPECTED_TRIANGLE_SHA256,
        )
        parsed = stage_wp785.create_minimal_nif_triangle.parse_minimal_nif_triangle(
            stage_wp785.TRIANGLE_DATA
        )
        self.assertEqual(len(parsed.vertices), 3)
        self.assertEqual(len(parsed.uvs), 3)
        self.assertEqual(parsed.indices, (0, 1, 2))
        self.assertEqual(parsed.texture_file, "openmw_ps3_triangle.dds")

    def test_triangle_texture_is_exact_and_self_parsing(self) -> None:
        self.assertEqual(len(stage_wp785.DDS_DATA), 144)
        self.assertEqual(
            hashlib.sha256(stage_wp785.DDS_DATA).hexdigest(),
            stage_wp785.EXPECTED_DDS_SHA256,
        )
        parsed = stage_wp785.create_minimal_dds_white.parse_minimal_dds_white(
            stage_wp785.DDS_DATA
        )
        self.assertEqual((parsed.width, parsed.height), (2, 2))

    def test_config_changes_only_diagnostic_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "openmw.cfg"
            config.write_text("resources=./resources\n", encoding="utf-8")
            stage_wp785.stage_wp770.append_diagnostic_config(
                config,
                config_suffix=stage_wp785.CONFIG_SUFFIX,
                marker=stage_wp785.CONFIG_MARKER,
            )
            text = config.read_text(encoding="utf-8")
            self.assertIn(stage_wp785.CONFIG_MARKER, text)
            self.assertIn("tes3mp-player-name=OpenMW PS3 WP785", text)
            self.assertIn("start=OpenMW PS3 Diagnostic Cell", text)
            self.assertNotIn("WP780", text)

    def test_shadow_settings_target_certified_world_lit_permutation(self) -> None:
        self.assertEqual(
            hashlib.sha256(stage_wp785.SHADOW_SETTINGS_DATA).hexdigest(),
            stage_wp785.EXPECTED_SHADOW_SETTINGS_SHA256,
        )
        text = stage_wp785.SHADOW_SETTINGS_DATA.decode("ascii")
        self.assertIn("enable shadows = true", text)
        self.assertIn("number of shadow maps = 3", text)
        self.assertIn("shadow map resolution = 256", text)


if __name__ == "__main__":
    unittest.main()
