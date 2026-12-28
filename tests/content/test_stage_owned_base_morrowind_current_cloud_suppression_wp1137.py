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

import stage_owned_base_morrowind_current_cloud_suppression_wp1137 as stage_wp1137


class StageOwnedBaseMorrowindCurrentCloudSuppressionWp1137Test(unittest.TestCase):
    def test_stage_adds_only_cloud_suppression_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "wp1137-stage"
            data_root = root / "owned-data"
            data_root.mkdir()
            profile = root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            audit = root / "audit.json"
            audit.write_text("{}\n", encoding="utf-8")
            with mock.patch.object(
                stage_wp1137.stage_wp805,
                "verify_owned_content",
                return_value={"tree_sha256": "owned", "required_goty_files": []},
            ), mock.patch.object(
                stage_wp1137.stage_wp770, "validate_output_root", return_value=output
            ), mock.patch.object(stage_wp1137.stage_wp805, "create_directory_link"):
                result = stage_wp1137.build_stage(
                    output, data_root, profile, audit, False
                )
            sentinel = output / "stage" / stage_wp1137.CLOUD_SUPPRESSION_SENTINEL
            self.assertEqual(result["work_package"], "WP-1137")
            self.assertEqual(result["wp1137_cloud_pass_variant"], "suppressed")
            self.assertEqual(result["wp1137_cloud_pass"], 2)
            self.assertTrue(result["wp1137_atmosphere_pass_unchanged"])
            self.assertEqual(sentinel.read_bytes(), stage_wp1137.CLOUD_SUPPRESSION_CONTENTS)
            self.assertEqual(
                result["only_payload_changes_from_wp1135"],
                [
                    {
                        "path": stage_wp1137.CLOUD_SUPPRESSION_SENTINEL.as_posix(),
                        "change": "added",
                    }
                ],
            )
            self.assertEqual(
                json.loads((output / "result.json").read_text(encoding="utf-8")), result
            )

    def test_runner_accepts_current_same_eboot_suppressed_stage(self) -> None:
        runner = (
            ROOT / "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
        ).read_text(encoding="utf-8-sig")
        self.assertIn("$wp1137Stage = $stage.work_package -eq 'WP-1137'", runner)
        self.assertIn("$stage.wp1137_cloud_pass_variant -eq 'suppressed'", runner)
        self.assertIn("[int]$stage.wp1137_cloud_pass -eq 2", runner)
        self.assertIn("-or $wp1137Stage", runner)


if __name__ == "__main__":
    unittest.main()
