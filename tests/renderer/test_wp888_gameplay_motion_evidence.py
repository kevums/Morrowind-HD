import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports" / "dependencies" / "wp888-gameplay-motion-certification.json"


class Wp888GameplayMotionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_controls_motion_and_post_motion_world_presentation_pass(self) -> None:
        run = self.report["candidate_runs"][-1]
        self.assertTrue(run["base_gate_passed"])
        self.assertTrue(run["third_person_gate_passed"])
        self.assertTrue(run["gameplay_gate_passed"])
        self.assertGreater(run["final_displacement"], 1.0)
        self.assertEqual(run["void_reset_lines"], 0)
        self.assertEqual(run["lua_error_lines"], 0)
        self.assertEqual(run["bad_alloc_lines"], 0)
        self.assertTrue(run["post_motion_presentation_observed"])
        self.assertGreater(run["post_motion_frame_world_draws"], 0)

    def test_automation_does_not_teleport_or_write_position(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(implementation["movement_source"], "OpenMW Lua self.controls")
        self.assertFalse(implementation["direct_position_write_used"])
        self.assertFalse(implementation["teleport_used"])
        self.assertEqual(implementation["movement_duration_seconds"], 0.5)

    def test_failed_candidate_is_retained_and_not_overclaimed(self) -> None:
        failed, passed = self.report["candidate_runs"]
        self.assertFalse(failed["gameplay_gate_passed"])
        self.assertEqual(failed["void_reset_lines"], 1)
        self.assertTrue(passed["gameplay_gate_passed"])
        self.assertIn("physical_dualshock_input", self.report["remaining_boundaries"])

    def test_package_and_owner_stage_pin_the_same_runtime(self) -> None:
        package = self.report["package"]
        stage = self.report["owner_stage"]
        self.assertEqual(package["eboot_sha256"], stage["eboot_sha256"])
        self.assertTrue(package["distributable"])
        self.assertFalse(package["contains_bethesda_content"])
        self.assertFalse(stage["distributable"])
        self.assertTrue(stage["owned_content_linked_not_copied"])

    def test_host_state_is_restored_and_hardware_is_deferred(self) -> None:
        control = self.report["host_test_control"]
        self.assertTrue(control["windows_tes3mp_server_preserved"])
        self.assertEqual(control["rpcs3_renderer_restored_to"], "Vulkan")
        self.assertFalse(self.report["verification"]["hardware_test_needed"])


if __name__ == "__main__":
    unittest.main()
