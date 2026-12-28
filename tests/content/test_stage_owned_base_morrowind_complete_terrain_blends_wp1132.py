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

import stage_owned_base_morrowind_complete_terrain_blends_wp1132 as stage_wp1132


class StageOwnedBaseMorrowindCompleteTerrainBlendsWp1132Test(unittest.TestCase):
    def test_stage_adds_only_second_and_third_layer_markers(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            output = temporary_root / "wp1132-stage"
            data_root = temporary_root / "owned-data"
            data_root.mkdir()
            profile = temporary_root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            reference_audit = temporary_root / "reference-audit.json"
            reference_audit.write_text("{}\n", encoding="utf-8")
            owned = {"tree_sha256": "owned-tree", "required_goty_files": []}
            with mock.patch.object(
                stage_wp1132.stage_wp805, "verify_owned_content", return_value=owned
            ), mock.patch.object(
                stage_wp1132.stage_wp770, "validate_output_root", return_value=output
            ), mock.patch.object(stage_wp1132.stage_wp805, "create_directory_link"):
                result = stage_wp1132.build_stage(
                    output, data_root, profile, reference_audit, False
                )

            self.assertEqual(result["work_package"], "WP-1132")
            self.assertTrue(result["terrain_blend_first_layer_enabled"])
            self.assertTrue(result["terrain_blend_second_layer_enabled"])
            self.assertTrue(result["terrain_blend_third_layer_enabled"])
            self.assertFalse(result["terrain_blend_fourth_layer_enabled"])
            self.assertEqual(
                result["only_payload_changes_from_wp1131"],
                [path.as_posix() for path in stage_wp1132.SENTINELS],
            )
            self.assertEqual(result["candidate_viewing_distance"], 4096)
            self.assertFalse(result["physical_ps3_evidence"])
            for path, contents in stage_wp1132.SENTINELS.items():
                self.assertEqual((output / "stage" / path).read_bytes(), contents)
            stored = json.loads((output / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(stored, result)


if __name__ == "__main__":
    unittest.main()
