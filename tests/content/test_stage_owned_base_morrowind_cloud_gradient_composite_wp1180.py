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

import stage_owned_base_morrowind_cloud_gradient_composite_wp1180 as stage_wp1180


class StageOwnedBaseMorrowindCloudGradientCompositeWp1180Test(
    unittest.TestCase
):
    def build(self, variant: str, output: Path) -> dict[str, object]:
        data_root = output.parent / "owned-data"
        data_root.mkdir(exist_ok=True)
        profile = output.parent / "profile.json"
        profile.write_text("{}\n", encoding="utf-8")
        audit = output.parent / "audit.json"
        audit.write_text("{}\n", encoding="utf-8")
        with mock.patch.object(
            stage_wp1180.stage_wp805,
            "verify_owned_content",
            return_value={"tree_sha256": "owned", "required_goty_files": []},
        ), mock.patch.object(
            stage_wp1180.stage_wp770, "validate_output_root", return_value=output
        ), mock.patch.object(stage_wp1180.stage_wp805, "create_directory_link"):
            return stage_wp1180.build_stage(
                variant, output, data_root, profile, audit, False
            )

    def test_control_replaces_only_the_exact_eboot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "control"
            result = self.build("control", output)
            self.assertEqual(result["wp1180_cloud_gradient_variant"], "control")
            self.assertFalse(result["wp1180_cloud_gradient_composite_enabled"])
            self.assertFalse((output / "stage" / stage_wp1180.SENTINEL).exists())
            self.assertEqual(
                result["only_payload_changes_from_wp1135"],
                [{"path": "USRDIR/EBOOT.BIN", "change": "replaced"}],
            )

    def test_candidate_adds_only_the_gradient_sentinel(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "candidate"
            result = self.build("candidate", output)
            self.assertTrue(result["wp1180_cloud_gradient_composite_enabled"])
            self.assertTrue(result["wp1180_per_fragment_wp1141_background"])
            self.assertTrue(result["wp1180_world_depth_occlusion_preserved"])
            self.assertTrue((output / "stage" / stage_wp1180.SENTINEL).is_file())
            self.assertEqual(len(result["only_payload_changes_from_wp1135"]), 2)

    def test_runner_pins_pair_contract_and_cell_image(self) -> None:
        runner = (
            ROOT
            / "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
        ).read_text(encoding="utf-8-sig")
        self.assertIn("$wp1180Stage = $stage.work_package -eq 'WP-1180'", runner)
        self.assertIn("@('control', 'candidate')", runner)
        self.assertIn(stage_wp1180.EBOOT_SHA256, runner)
        self.assertIn("wp1180_per_fragment_wp1141_background", runner)
        self.assertIn("hardware_test_requested", runner)

        wrapper = (
            ROOT / "scripts/run-cloud-gradient-targeted-rpcs3-wp1180.ps1"
        ).read_text(encoding="utf-8-sig")
        self.assertIn("New-Item -ItemType Junction", wrapper)
        self.assertIn("run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1", wrapper)
        self.assertIn("WP1180 targeted title junction drifted", wrapper)
        self.assertIn("Refusing to remove an unexpected RPCS3 title path", wrapper)
        self.assertIn(stage_wp1180.EBOOT_SHA256, wrapper)
        self.assertIn("wp1180_targeted_variant_marker_correct", wrapper)
        self.assertIn("wp1180_targeted_frame_gate_passed", wrapper)
        self.assertIn("native_world_readback_independent_passed", wrapper)
        self.assertIn("wp1055_route_stages_ordered", wrapper)
        self.assertIn("door-transition-frame.ppm", wrapper)
        self.assertIn("wp1180_targeted_door_nonblack_pixels", wrapper)
        self.assertIn("Groups['nonblack'].Value -gt 900000", wrapper)
        self.assertIn("Groups['world'].Value -gt 650000", wrapper)
        self.assertIn("ReuseEvidence", wrapper)


if __name__ == "__main__":
    unittest.main()
