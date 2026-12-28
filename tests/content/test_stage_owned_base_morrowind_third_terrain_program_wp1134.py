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

import stage_owned_base_morrowind_third_terrain_program_wp1134 as stage_wp1134


class StageOwnedBaseMorrowindThirdTerrainProgramWp1134Test(unittest.TestCase):
    def test_same_eboot_program_classes_are_mutually_exclusive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data_root = root / "owned-data"
            data_root.mkdir()
            profile = root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            audit = root / "audit.json"
            audit.write_text("{}\n", encoding="utf-8")
            results = {}
            for program_class in ("exact", "write-normals"):
                output = root / f"stage-{program_class}"
                with mock.patch.object(
                    stage_wp1134.stage_wp805,
                    "verify_owned_content",
                    return_value={"tree_sha256": "owned", "required_goty_files": []},
                ), mock.patch.object(
                    stage_wp1134.stage_wp770, "validate_output_root", return_value=output
                ), mock.patch.object(stage_wp1134.stage_wp805, "create_directory_link"):
                    result = stage_wp1134.build_stage(
                        program_class, output, data_root, profile, audit, False
                    )
                config = stage_wp1134.PROGRAMS[program_class]
                sentinel = config["sentinel"]
                self.assertEqual((output / "stage" / sentinel).read_bytes(), config["contents"])
                self.assertEqual(
                    result["only_payload_changes_from_wp1133"],
                    [stage_wp1134.EBOOT_PATH.as_posix(), sentinel.as_posix()],
                )
                self.assertEqual(result["eboot_sha256"], stage_wp1134.EBOOT_SHA256)
                self.assertTrue(result["terrain_blend_third_layer_enabled"])
                self.assertFalse(result["terrain_blend_third_layer_complete"])
                self.assertEqual(
                    json.loads((output / "result.json").read_text(encoding="utf-8")),
                    result,
                )
                results[program_class] = result
            self.assertEqual(results["exact"]["work_package"], "WP-1134")
            self.assertEqual(results["write-normals"]["work_package"], "WP-1135")
            self.assertEqual(
                results["exact"]["eboot_sha256"], results["write-normals"]["eboot_sha256"]
            )


if __name__ == "__main__":
    unittest.main()
