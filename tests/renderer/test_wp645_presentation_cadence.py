import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp645PresentationCadenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = (
            ROOT / "platform/ps3/renderer/PresentationCadencePolicy.hpp"
        ).read_text()
        cls.profile = (
            ROOT / "platform/ps3/renderer/DisplayProfilePolicy.hpp"
        ).read_text()
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text()
        cls.probe = (
            ROOT / "platform/ps3/rsx/cadence_probe_main.cpp"
        ).read_text()
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text()
        cls.runner = (ROOT / "scripts/run-probe-rpcs3.ps1").read_text()
        cls.evidence = json.loads(
            (ROOT / "reports/renderer/wp645-presentation-cadence.json").read_text()
        )

    def test_profile_targets_are_connected(self):
        self.assertIn("1, 60, false, false", self.profile)
        self.assertIn("1, 30, false, false", self.profile)
        self.assertIn("2, 30, true, true", self.profile)
        self.assertIn(
            "= plan.targetPresentationsPerSecond;",
            self.device,
        )
        targets = self.evidence["profile_targets"]
        self.assertEqual(
            [target.get("target_presentations_per_second", 30) for target in targets],
            [60, 30, 30],
        )
        self.assertTrue(all(target["cadence_connected"] for target in targets))

    def test_policy_uses_drift_free_slots_and_no_catch_up_burst(self):
        for token in (
            "slot * PresentationCadenceUsecsPerSecond / targetFps",
            "queueLeadUsecs",
            "currentSlot - selectedSlot",
            "decision.missedSlots",
            "state.nextSlot = selectedSlot + 1U",
            "nowUsecs < state.epochUsecs",
        ):
            self.assertIn(token, self.policy)
        policy = self.evidence["policy"]
        self.assertFalse(policy["cumulative_integer_period_drift"])
        self.assertIn("no_catch_up_burst", policy["late_frame_behavior"])

    def test_production_paces_before_flip_and_exposes_counters(self):
        pace = self.device.index("bool RsxRenderDevice::pacePresentation()")
        present = self.device.index("bool RsxRenderDevice::present()")
        flip = self.device.index("gcmSetFlip(mContext, mRenderIndex)", present)
        pace_call = self.device.index("pacePresentation()", present)
        self.assertLess(pace_call, flip)
        self.assertGreater(pace, present)
        for token in (
            "sysGetSystemTime()",
            "Renderer::planPresentationCadence",
            "sysUsleep(decision.waitUsecs)",
            "OPENMW_PS3_PRESENTATION_CADENCE_CONFIG",
            "OPENMW_PS3_PRESENTATION_CADENCE_RESULT",
        ):
            self.assertIn(token, self.device)
        self.assertIn("missed_slots", self.evidence["production_integration"]["counters"])

    def test_cell_probe_uses_real_1080p30_device_path(self):
        for token in (
            "DisplayProfile::FullHd1080p30",
            "device.runClearTriangleProbe",
            "device.presentationCadenceStats",
            "surface.width == 1920",
            "cadence.targetPresentationsPerSecond == 30",
            "elapsedUsecs >= MinimumElapsedUsecs",
        ):
            self.assertIn(token, self.probe)
        self.assertIn("add_executable(openmw_ps3_cadence_probe", self.cmake)
        cell = self.evidence["verification"]["cell_gcc13"]
        self.assertTrue(cell["cadence_probe_linked"])
        self.assertEqual(cell["cadence_probe_elf_bytes"], 1_642_104)

    def test_rpcs3_focused_runtime_pass_is_bounded(self):
        self.assertIn("'cadence'", self.runner)
        self.assertIn("OPENMW_PS3_CADENCE_PROBE_END failures=0", self.runner)
        result = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(result["passed"])
        self.assertEqual(result["surface"], [1920, 1080])
        self.assertEqual(result["frames_presented"], 4)
        self.assertEqual(result["target_presentations_per_second"], 30)
        self.assertEqual(result["plans"], 4)
        self.assertGreater(result["waits"], 0)
        self.assertGreaterEqual(
            result["elapsed_microseconds"],
            result["minimum_accepted_elapsed_microseconds"],
        )
        self.assertEqual(result["rejected_requests"], 0)

    def test_physical_boundary_and_wp625_are_preserved(self):
        package = ROOT / self.evidence["current_hardware_checkpoint"]["package"]
        self.assertTrue(package.is_file())
        self.assertEqual(package.stat().st_size, 20_738_448)
        checkpoint = self.evidence["current_hardware_checkpoint"]
        self.assertTrue(checkpoint["unchanged"])
        self.assertTrue(checkpoint["wp625_handoff_trace_pending"])
        self.assertFalse(checkpoint["wp645_game_package_created"])
        self.assertIn("physical 1080p30 sustained", self.evidence["claims_not_made"])
        self.assertFalse(
            self.evidence["rpcs3"]["all_in_one_probe_observation"]["accepted_as_cadence_result"]
        )


if __name__ == "__main__":
    unittest.main()
