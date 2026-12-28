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

import stage_owned_base_morrowind_atmosphere_manual_fade_wp1139 as stage_wp1139


class StageOwnedBaseMorrowindAtmosphereManualFadeWp1139Test(unittest.TestCase):
    def build(self, variant: str, output: Path) -> dict[str, object]:
        data_root = output.parent / "owned-data"
        data_root.mkdir(exist_ok=True)
        profile = output.parent / "profile.json"
        profile.write_text("{}\n", encoding="utf-8")
        audit = output.parent / "audit.json"
        audit.write_text("{}\n", encoding="utf-8")
        with mock.patch.object(
            stage_wp1139.stage_wp805,
            "verify_owned_content",
            return_value={"tree_sha256": "owned", "required_goty_files": []},
        ), mock.patch.object(
            stage_wp1139.stage_wp770, "validate_output_root", return_value=output
        ), mock.patch.object(stage_wp1139.stage_wp805, "create_directory_link"):
            return stage_wp1139.build_stage(
                variant, output, data_root, profile, audit, False
            )

    def test_control_replaces_only_eboot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "control"
            result = self.build("control", output)
            self.assertEqual(result["wp1139_atmosphere_fade_variant"], "control")
            self.assertFalse(result["wp1139_manual_atmosphere_fade_enabled"])
            self.assertFalse((output / "stage" / stage_wp1139.SENTINEL).exists())
            self.assertEqual(
                result["only_payload_changes_from_wp1135"],
                [{"path": "USRDIR/EBOOT.BIN", "change": "replaced"}],
            )

    def test_candidate_adds_only_sentinel_beyond_same_eboot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "candidate"
            result = self.build("manual-fade", output)
            self.assertTrue(result["wp1139_manual_atmosphere_fade_enabled"])
            self.assertTrue(result["wp1139_fog_clear_background_preserved"])
            self.assertTrue((output / "stage" / stage_wp1139.SENTINEL).is_file())
            self.assertEqual(len(result["only_payload_changes_from_wp1135"]), 2)

    def test_runner_accepts_both_variants_and_pins_eboot(self) -> None:
        runner = (
            ROOT / "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
        ).read_text(encoding="utf-8-sig")
        self.assertIn("$wp1139Stage = $stage.work_package -eq 'WP-1139'", runner)
        self.assertIn("@('control', 'manual-fade')", runner)
        self.assertIn(stage_wp1139.EBOOT_SHA256, runner)


if __name__ == "__main__":
    unittest.main()
