from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stage_owned_base_morrowind_second_terrain_blend_census_wp1133 as stage_wp1133


class StageOwnedBaseMorrowindSecondTerrainBlendCensusWp1133Test(unittest.TestCase):
    def test_stage_adds_second_layer_and_deep_census_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "wp1133-stage"
            data_root = root / "owned-data"
            data_root.mkdir()
            profile = root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            audit = root / "audit.json"
            audit.write_text("{}\n", encoding="utf-8")
            with mock.patch.object(
                stage_wp1133.stage_wp805,
                "verify_owned_content",
                return_value={"tree_sha256": "owned", "required_goty_files": []},
            ), mock.patch.object(
                stage_wp1133.stage_wp770, "validate_output_root", return_value=output
            ), mock.patch.object(stage_wp1133.stage_wp805, "create_directory_link"):
                result = stage_wp1133.build_stage(output, data_root, profile, audit, False)
            self.assertEqual(result["work_package"], "WP-1133")
            self.assertTrue(result["terrain_blend_first_layer_enabled"])
            self.assertTrue(result["terrain_blend_second_layer_enabled"])
            self.assertFalse(result["terrain_blend_third_layer_enabled"])
            self.assertTrue(result["terrain_blend_deep_census_enabled"])
            self.assertEqual(
                result["only_payload_changes_from_wp1131"],
                [path.as_posix() for path in stage_wp1133.SENTINELS],
            )
            for path, contents in stage_wp1133.SENTINELS.items():
                self.assertEqual((output / "stage" / path).read_bytes(), contents)
            self.assertEqual(
                json.loads((output / "result.json").read_text(encoding="utf-8")), result
            )


if __name__ == "__main__":
    unittest.main()
