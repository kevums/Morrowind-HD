import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp650VideoModeRestoreSafetyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy_path = (
            ROOT / "platform/ps3/renderer/VideoModeRestorePolicy.hpp"
        )
        cls.policy = cls.policy_path.read_text()
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text()
        cls.header = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text()
        cls.policy_test = (
            ROOT / "tests/renderer/test_video_mode_restore_policy.cpp"
        ).read_text()
        cls.evidence = json.loads(
            (ROOT / "reports/renderer/wp650-video-mode-restore-safety.json")
            .read_text()
        )

    def test_capacity_policy_has_exact_retain_safe_and_invalid_exits(self):
        for token in (
            "canRepresent(buffers, original)",
            "if (!current.framePacked)",
            "VideoModeRestoreTarget::Safe720p",
            "if (!canRepresent(buffers, Safe720p))",
        ):
            self.assertIn(token, self.policy)
        policy = self.evidence["restore_policy"]
        self.assertEqual(policy["original_fits_selected_buffers"], "restore_original")
        self.assertEqual(
            policy["original_does_not_fit_current_is_ordinary"],
            "retain_current_ordinary",
        )
        self.assertEqual(
            policy[
                "original_does_not_fit_current_is_framepacked_safe_720_fits"
            ],
            "force_ordinary_720p",
        )

    def test_host_policy_matrix_covers_partial_initialization(self):
        for token in (
            "keepOrdinary720",
            "packedToSafe720",
            "packedToOriginalSd",
            "failedInitUsesAdopted1080",
            "true, fullHd, packed, {}",
        ):
            self.assertIn(token, self.policy_test)
        self.assertEqual(
            self.evidence["verification"]["host_release_full"]["passed"], 22
        )

    def test_every_successful_configuration_is_tracked_and_verified(self):
        configure = self.device.index("const auto configure = [this]")
        success = self.device.index(
            "mConfiguredVideoResolution = resolutionId", configure
        )
        returned = self.device.index("return true;", success)
        self.assertLess(success, returned)
        self.assertIn(
            "observedState.displayMode.resolution\n"
            "                == mRequestedVideoResolution",
            self.device,
        )
        self.assertIn('recordTransition("target_state_advisory"', self.device)
        integration = self.evidence["production_integration"]
        self.assertTrue(integration["intermediate_720p_transition_recorded"])
        self.assertTrue(integration["final_video_state_resolution_verified"])

    def test_restore_uses_one_complete_buffer_set_and_its_pitch(self):
        for token in (
            "runtimeBuffersReady",
            "adoptedBuffersReady",
            "mAdoptedDisplayBuffers[0].pitch",
            "== mAdoptedDisplayBuffers[1].pitch",
            "gcmSetDisplayBuffer(index, offsets[index], capacity.pitch",
            "configuration.pitch = capacity.pitch",
            "OPENMW_PS3_VIDEO_MODE_RESTORE schema=1",
        ):
            self.assertIn(token, self.device)
        restore = self.device.index("static_cast<void>(restoreVideoMode());")
        release = self.device.index("for (FrameBuffer& frameBuffer", restore)
        self.assertLess(restore, release)

    def test_rpcs3_restored_720p_with_live_1080p_pitch(self):
        result = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(result["passed"])
        self.assertEqual(result["runtime_mode"], [1920, 1080])
        self.assertEqual(result["restore_target"], "original")
        self.assertEqual(result["buffer_source"], "runtime")
        self.assertTrue(result["buffers_registered"])
        self.assertEqual(result["video_configure_result"], 0)
        self.assertEqual(result["restored_size"], [1280, 720])
        self.assertEqual(result["registered_pitch_bytes"], 7680)
        identity = self.evidence["source_identity"]["policy"]
        self.assertEqual(self.policy_path.stat().st_size, identity["bytes"])
        self.assertEqual(
            hashlib.sha256(self.policy_path.read_bytes()).hexdigest(),
            identity["sha256"],
        )

    def test_physical_boundary_and_wp625_are_preserved(self):
        checkpoint = self.evidence["current_hardware_checkpoint"]
        package = ROOT / checkpoint["package"]
        self.assertTrue(package.is_file())
        self.assertEqual(package.stat().st_size, checkpoint["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            checkpoint["sha256"],
        )
        self.assertTrue(checkpoint["unchanged"])
        self.assertTrue(checkpoint["wp625_handoff_trace_pending"])
        self.assertFalse(checkpoint["wp650_game_package_created"])
        self.assertIn(
            "physical frame-packed restore verified",
            self.evidence["claims_not_made"],
        )


if __name__ == "__main__":
    unittest.main()
