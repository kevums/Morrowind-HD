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

import stage_owned_base_morrowind_first_terrain_blend_wp1131 as stage_wp1131


class StageOwnedBaseMorrowindFirstTerrainBlendWp1131Test(unittest.TestCase):
    def test_stage_adds_only_first_terrain_blend_sentinel(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            output = temporary_root / "wp1131-stage"
            data_root = temporary_root / "owned-data"
            data_root.mkdir()
            profile = temporary_root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            reference_audit = temporary_root / "reference-audit.json"
            reference_audit.write_text("{}\n", encoding="utf-8")
            owned = {"tree_sha256": "owned-tree", "required_goty_files": []}
            with mock.patch.object(
                stage_wp1131.stage_wp805,
                "verify_owned_content",
                return_value=owned,
            ), mock.patch.object(
                stage_wp1131.stage_wp770,
                "validate_output_root",
                return_value=output,
            ), mock.patch.object(
                stage_wp1131.stage_wp805,
                "create_directory_link",
            ):
                result = stage_wp1131.build_stage(
                    output, data_root, profile, reference_audit, False
                )

            self.assertEqual(result["work_package"], "WP-1131")
            self.assertTrue(result["terrain_blend_first_layer_enabled"])
            self.assertFalse(result["terrain_blend_second_layer_enabled"])
            self.assertEqual(
                result["only_payload_changes_from_wp1130"],
                ["USRDIR/openmw/wp970-terrain-blend-native.enabled"],
            )
            self.assertEqual(result["candidate_viewing_distance"], 4096)
            self.assertTrue(result["compressed_texture_residency_enabled"])
            self.assertFalse(result["physical_ps3_evidence"])
            self.assertEqual(
                (output / "stage" / stage_wp1131.SENTINEL_PATH).read_bytes(),
                stage_wp1131.SENTINEL_BYTES,
            )
            stored = json.loads((output / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(stored, result)


if __name__ == "__main__":
    unittest.main()
