from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp400-framepacked-preflight.json"
POLICY_HPP = ROOT / "platform" / "ps3" / "stereo" / "StereoPresentationPolicy.hpp"
POLICY_CPP = ROOT / "platform" / "ps3" / "stereo" / "StereoPresentationPolicy.cpp"
DEVICE_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
PROBE_MAIN = ROOT / "platform" / "ps3" / "rsx" / "probe_main.cpp"
BUILD_SCRIPT = ROOT / "scripts" / "build-rsx-probe.sh"
RPCS3_SCRIPT = ROOT / "scripts" / "run-probe-rpcs3.ps1"
HARDWARE_CHECK = ROOT / "docs" / "wp400-hardware-framepacked-check.md"


class FramePackedEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.policy_header = POLICY_HPP.read_text(encoding="utf-8")
        cls.policy_source = POLICY_CPP.read_text(encoding="utf-8")
        cls.device = DEVICE_CPP.read_text(encoding="utf-8")
        cls.probe_main = PROBE_MAIN.read_text(encoding="utf-8")
        cls.build_script = BUILD_SCRIPT.read_text(encoding="utf-8")
        cls.rpcs3_script = RPCS3_SCRIPT.read_text(encoding="utf-8")
        cls.hardware_check = HARDWARE_CHECK.read_text(encoding="utf-8")

    def test_exact_framepacked_layout_and_pass_order(self) -> None:
        policy = self.evidence["policy"]
        self.assertEqual(policy["surface"], [1280, 1470])
        self.assertEqual(policy["left_eye"],
                         {"x": 0, "y": 0, "width": 1280, "height": 720, "pass": 0})
        self.assertEqual(policy["blanking"], {"y": 720, "height": 30})
        self.assertEqual(policy["right_eye"],
                         {"x": 0, "y": 750, "width": 1280, "height": 720, "pass": 1})
        self.assertIn("1280", self.policy_header)
        self.assertIn("1470", self.policy_header)
        self.assertIn("Eye::Left, 0, 0, 1280, 720", self.policy_header)
        self.assertIn("Eye::Right, 0, 750, 1280, 720", self.policy_header)

    def test_depth_scale_is_presentation_only_and_doubly_clamped(self) -> None:
        scaler = self.evidence["depth_scaler"]
        self.assertTrue(scaler["range_clamped"])
        self.assertTrue(scaler["parallax_clamped"])
        self.assertTrue(scaler["zero_setting_tested"])
        self.assertFalse(scaler["release_limits_hardware_certified"])
        self.assertIn("std::clamp(requestedDepthScale", self.policy_source)
        self.assertIn("requestedParallax > limits.maximumParallaxNdc", self.policy_source)
        self.assertIn("including at zero", self.policy_header)
        self.assertIn("the two projections deliberately become identical",
                      self.policy_header)

    def test_native_path_queries_before_blocking_configuration(self) -> None:
        mode = self.evidence["native_mode_path"]
        self.assertEqual(mode["resolution_id"], "0x81")
        self.assertTrue(mode["configuration_blocking"])
        self.assertTrue(mode["requires_720p_probe_baseline"])
        availability = self.device.index("videoGetResolutionAvailability")
        planning = self.device.index("planVideoModeTransition", availability)
        initialize = self.device[
            self.device.index("bool RsxRenderDevice::initialize()"):
            self.device.index("bool RsxRenderDevice::beginFrame()")
        ]
        allocation = initialize.index("allocateSurfaces()")
        configure = initialize.index("configureVideo()")
        self.assertLess(availability, planning)
        self.assertLess(initialize.index("initializeVideo()"), allocation)
        self.assertLess(allocation, configure)
        self.assertIn("mVideoTransitionPlan.requiresBaseline720p", self.device)
        self.assertIn("configure(VIDEO_RESOLUTION_720, VIDEO_ASPECT_16_9",
                      self.device)
        self.assertIn("registerRuntime(1280, 720)", self.device)
        self.assertIn("OPENMW_PS3_VIDEO_MODE_TRANSITION", self.device)
        self.assertIn("OPENMW_PS3_VIDEO_MODE_RESTORE", self.device)
        self.assertIn('"safe_720"', self.device)

    def test_two_eye_regions_gap_and_single_flip_are_enforced(self) -> None:
        self.assertIn("drawFramePackedStereoFrame", self.device)
        self.assertIn("Layout.eyes[eye]", self.device)
        self.assertIn("rsxSetScissor", self.device)
        self.assertIn("result.blankingPixels", self.device)
        self.assertIn("result.flipsSubmitted = 1", self.device)
        self.assertIn("result.stereoPairsPresented = 1", self.device)
        self.assertIn("result.flipsSubmitted == result.stereoPairsPresented", self.device)

    def test_rpcs3_records_honest_unavailable_boundary_and_full_regression(self) -> None:
        preflight = self.evidence["rpcs3_preflight"]
        regression = self.evidence["ordinary_mode_regression"]
        boundary = self.evidence["evidence_boundary"]
        self.assertEqual(preflight["availability_code"], 0)
        self.assertFalse(preflight["mode_configuration_attempted"])
        self.assertTrue(preflight["depth_policy_passed"])
        self.assertEqual(preflight["guest_failures"], 0)
        self.assertTrue(regression["rpcs3_log_sha256"])
        self.assertTrue(all(regression[key] for key in (
            "clear_triangle_passed", "texture_state_passed", "native_world_passed",
            "shadow_cascades_passed", "render_targets_passed", "upload_epochs_passed")))
        self.assertFalse(boundary["native_mode_configuration_executed"])
        self.assertFalse(boundary["hdmi_3d_infoframe"])
        self.assertFalse(boundary["physical_console"])

    def test_artifacts_are_two_file_redistributable_probes(self) -> None:
        physical = self.evidence["physical_probe_artifact"]
        baseline = self.evidence["rolling_baseline"]
        self.assertEqual(physical["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(baseline["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertTrue(physical["redistributable"])
        self.assertTrue(baseline["redistributable"])
        self.assertEqual(physical["package_bytes"], 195056)
        self.assertEqual(baseline["package_bytes"], 208304)
        self.assertIn("OPENMW_PS3_FRAME_PACKED_PROBE", self.build_script)
        self.assertIn("'framepacked'", self.rpcs3_script)

    def test_physical_gate_is_bounded_and_requests_recoverable_files(self) -> None:
        gate = self.evidence["hardware_gate"]
        self.assertTrue(gate["action_requested"])
        self.assertIn("openmw_ps3_wp400_framepacked.txt", gate["requested_files"][0])
        self.assertIn("openmw_ps3_wp400_framepacked.ppm", gate["requested_files"][1])
        self.assertIn("set the current output to 720p", self.hardware_check)
        self.assertIn("do not keep", self.hardware_check)
        self.assertIn("sleep(12)", self.device)
        self.assertIn("openmw_ps3_wp400_framepacked.ppm", self.device)
        self.assertIn("openmw_ps3_wp400_framepacked.txt", self.device)
        self.assertIn("OPENMW_PS3_FRAME_PACKED_RESULT", self.probe_main)


if __name__ == "__main__":
    unittest.main()
