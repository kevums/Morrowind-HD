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

import stage_owned_base_morrowind_compressed_view_distance_wp1130 as stage_wp1130


class StageOwnedBaseMorrowindCompressedViewDistanceWp1130Test(unittest.TestCase):
    def test_stage_is_bounded_to_eboot_and_view_distance(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            output = temporary_root / "wp1130-stage"
            data_root = temporary_root / "owned-data"
            data_root.mkdir()
            profile = temporary_root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            reference_audit = temporary_root / "reference-audit.json"
            reference_audit.write_text("{}\n", encoding="utf-8")
            owned = {
                "tree_sha256": "owned-tree",
                "required_goty_files": [],
            }
            with mock.patch.object(
                stage_wp1130.stage_wp805,
                "verify_owned_content",
                return_value=owned,
            ), mock.patch.object(
                stage_wp1130.stage_wp770,
                "validate_output_root",
                return_value=output,
            ), mock.patch.object(
                stage_wp1130.stage_wp805,
                "create_directory_link",
            ):
                result = stage_wp1130.build_stage(
                    output,
                    data_root,
                    profile,
                    reference_audit,
                    False,
                )

            self.assertEqual(result["work_package"], "WP-1130")
            self.assertEqual(result["control_viewing_distance"], 3072)
            self.assertEqual(result["candidate_viewing_distance"], 4096)
            self.assertTrue(result["compressed_texture_residency_enabled"])
            self.assertEqual(
                result["only_payload_changes_from_wp1128"],
                ["USRDIR/EBOOT.BIN", "USRDIR/config/openmw/settings.cfg"],
            )
            self.assertFalse(result["physical_ps3_evidence"])
            settings = (
                output / "stage/USRDIR/config/openmw/settings.cfg"
            ).read_text(encoding="utf-8")
            self.assertIn("viewing distance = 4096", settings)
            self.assertNotIn("viewing distance = 3072", settings)
            stored = json.loads((output / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(stored, result)


if __name__ == "__main__":
    unittest.main()
