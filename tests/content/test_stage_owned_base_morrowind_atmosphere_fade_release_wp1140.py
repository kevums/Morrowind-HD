from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import stage_owned_base_morrowind_atmosphere_fade_release_wp1140 as stage_wp1140


class StageOwnedBaseMorrowindAtmosphereFadeReleaseWp1140Test(unittest.TestCase):
    def test_stage_is_no_sentinel_release_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "stage"
            data_root = root / "owned-data"
            data_root.mkdir()
            profile = root / "profile.json"
            profile.write_text("{}\n", encoding="utf-8")
            audit = root / "audit.json"
            audit.write_text("{}\n", encoding="utf-8")
            with mock.patch.object(
                stage_wp1140.stage_wp805,
                "verify_owned_content",
                return_value={"tree_sha256": "owned", "required_goty_files": []},
            ), mock.patch.object(
                stage_wp1140.stage_wp770, "validate_output_root", return_value=output
            ), mock.patch.object(stage_wp1140.stage_wp805, "create_directory_link"):
                result = stage_wp1140.build_stage(
                    output, data_root, profile, audit, False
                )
            self.assertTrue(result["wp1140_atmosphere_fade_release_candidate"])
            self.assertTrue(result["wp1140_exact_openmw_atmosphere_alpha"])
            self.assertTrue(result["wp1140_enable_sentinel_absent"])
            self.assertTrue(result["wp1140_release_candidate_rejected"])
            self.assertFalse(result["release_behavior_promoted"])
            self.assertFalse((output / "stage" / stage_wp1140.RETIRED_SENTINEL).exists())
            self.assertEqual(
                result["only_payload_changes_from_wp1135"],
                [{"path": "USRDIR/EBOOT.BIN", "change": "replaced"}],
            )

    def test_runner_accepts_release_stage_and_pins_eboot(self) -> None:
        runner = (
            ROOT / "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
        ).read_text(encoding="utf-8-sig")
        self.assertIn("$wp1140Stage = $stage.work_package -eq 'WP-1140'", runner)
        self.assertIn(stage_wp1140.EBOOT_SHA256, runner)


if __name__ == "__main__":
    unittest.main()
