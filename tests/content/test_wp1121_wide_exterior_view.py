from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1121WideExteriorViewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001/wide-exterior-view-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1121-wide-exterior-view.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 15)
        self.assertEqual(self.verification["checks_total"], 15)
        self.assertEqual(self.verification, self.report)

    def test_same_eboot_changes_only_view_direction(self) -> None:
        self.assertEqual(
            self.verification["control"]["markers"]["target_x"], -10453.0
        )
        self.assertEqual(
            self.verification["control"]["markers"]["target_y"], -71858.0
        )
        self.assertEqual(
            self.verification["refined"]["markers"]["target_x"], -10050.0
        )
        self.assertEqual(
            self.verification["refined"]["markers"]["target_y"], -75850.0
        )
        self.assertGreater(
            abs(
                self.verification["control"]["markers"]["yaw"]
                - self.verification["refined"]["markers"]["yaw"]
            ),
            1.5,
        )

    def test_open_marsh_classifies_the_world_gap(self) -> None:
        metrics = self.verification["refined"]["image_metrics"]
        self.assertGreaterEqual(metrics["sky_pixels"], 350_000)
        self.assertGreaterEqual(metrics["dark_world_pixels"], 300_000)
        self.assertGreaterEqual(metrics["bottom_quarter_dark_world_pixels"], 180_000)
        self.assertGreaterEqual(metrics["pale_horizon_pixels"], 100_000)
        self.assertGreaterEqual(metrics["pale_horizon_row_span"], 100)
        self.assertFalse(self.verification["land_generation_blank"])
        self.assertFalse(self.verification["distant_reference_visibility_complete"])
        self.assertFalse(self.verification["pale_horizon_root_cause_proven"])

    def test_residency_health_and_performance_are_preserved(self) -> None:
        for run in (self.verification["control"], self.verification["refined"]):
            self.assertGreaterEqual(run["ground_cover_activation_count"], 30)
            self.assertEqual(run["forbidden_distant_activation_count"], 0)
            self.assertGreaterEqual(run["minimum_available_bytes"], 8 * 1024 * 1024)
            self.assertGreaterEqual(run["simulation_fps_average"], 30.0)

    def test_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(
            self.verification["single_player_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(
            self.verification["tes3mp_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])

    def test_packaging_and_runner_guards_lock_the_safe_eboot(self) -> None:
        expected_eboot = self.verification["eboot_sha256"]
        package_script = (
            ROOT / "scripts/package-openmw-nativepack-wp1121.sh"
        ).read_text(encoding="utf-8")
        self.assertIn(self.verification["raw_openmw_sha256"], package_script)
        self.assertIn("[[ \"${opd_size}\" == \"280578\" ]]", package_script)
        self.assertIn("retainNearPosition.*clone", package_script)
        for name in (
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
        ):
            runner = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1121Stage", runner)
            self.assertIn(expected_eboot, runner)

    def test_overlay_is_diagnostic_and_target_bounded(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1121-ps3-wide-exterior-view.patch"
        ).read_text(encoding="utf-8")
        self.assertIn("wp1121-wide-exterior-marsh-view.enabled", overlay)
        self.assertIn("Ps3WideExteriorMarshLookTargetX = -10050.0F", overlay)
        self.assertIn("Ps3WideExteriorMarshLookTargetY = -75850.0F", overlay)
        self.assertIn("ordinary_controller_yaw=1 direct_camera_write=0", overlay)


if __name__ == "__main__":
    unittest.main()
