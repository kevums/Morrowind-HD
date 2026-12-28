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

import stage_owned_base_morrowind_current_town_view_wp1136 as stage_wp1136


class StageOwnedBaseMorrowindCurrentTownViewWp1136Test(unittest.TestCase):
    def test_stage_removes_only_marsh_camera_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "wp1136-stage"
            data_root = root / "owned-data"
            data_root.mkdir()
            profile = root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            audit = root / "audit.json"
            audit.write_text("{}\n", encoding="utf-8")
            with mock.patch.object(
                stage_wp1136.stage_wp805,
                "verify_owned_content",
                return_value={"tree_sha256": "owned", "required_goty_files": []},
            ), mock.patch.object(
                stage_wp1136.stage_wp770, "validate_output_root", return_value=output
            ), mock.patch.object(stage_wp1136.stage_wp805, "create_directory_link"):
                result = stage_wp1136.build_stage(
                    output, data_root, profile, audit, False
                )
            self.assertEqual(result["work_package"], "WP-1136")
            self.assertEqual(result["wide_exterior_view_mode"], "town-control")
            self.assertFalse(result["wide_exterior_marsh_view_enabled"])
            self.assertFalse((output / "stage" / stage_wp1136.MARSH_SENTINEL).exists())
            self.assertEqual(
                result["only_payload_changes_from_wp1135"],
                [{"path": stage_wp1136.MARSH_SENTINEL.as_posix(), "change": "removed"}],
            )
            self.assertEqual(
                json.loads((output / "result.json").read_text(encoding="utf-8")), result
            )


if __name__ == "__main__":
    unittest.main()
