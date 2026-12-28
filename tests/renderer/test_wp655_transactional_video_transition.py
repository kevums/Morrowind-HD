import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp655TransactionalVideoTransitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy_path = (
            ROOT / "platform/ps3/renderer/VideoModeTransitionPolicy.hpp"
        )
        cls.policy = cls.policy_path.read_text()
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text()
        cls.header = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text()
        cls.policy_test = (
            ROOT / "tests/renderer/test_video_mode_transition_policy.cpp"
        ).read_text()
        cls.evidence = json.loads(
            (ROOT / "reports/renderer/wp655-transactional-video-transition.json")
            .read_text()
        )

    def test_policy_matrix_covers_growth_reuse_and_framepacked_bridges(self):
        for token in (
            "growTo1080",
            "shrinkTo720",
            "packedFrom1080",
            "packedFrom1080WithoutAdopted",
            "packedFrom480",
            "alreadyPacked",
        ):
            self.assertIn(token, self.policy_test)
        matrix = self.evidence["policy_matrix"]
        self.assertEqual(matrix["720p_to_1080p"]["runtime_pitch"], 7680)
        self.assertEqual(
            matrix["1080p_to_framepacked_without_adopted_pair"]
            ["runtime_capacity_height"],
            1470,
        )

    def test_initialization_plans_then_allocates_then_configures(self):
        initialize = self.device[
            self.device.index("bool RsxRenderDevice::initialize()"):
            self.device.index("bool RsxRenderDevice::beginFrame()")
        ]
        plan = initialize.index('runStage("video_plan"')
        allocate = initialize.index('runStage("display_surfaces"')
        configure = initialize.index('runStage("video_configure"')
        self.assertLess(plan, allocate)
        self.assertLess(allocate, configure)
        self.assertIn("VideoModeTransitionPlan mVideoTransitionPlan", self.header)

    def test_capacity_is_allocated_before_target_registration(self):
        surfaces = self.device[
            self.device.index("bool RsxRenderDevice::allocateSurfaces()"):
            self.device.index("bool RsxRenderDevice::allocateRenderTarget")
        ]
        configure = self.device[
            self.device.index("bool RsxRenderDevice::configureVideo()"):
            self.device.index("bool RsxRenderDevice::restoreVideoMode()")
        ]
        self.assertIn("mVideoTransitionPlan.runtimeBuffers.pitch", surfaces)
        self.assertIn("* mDisplayBufferCapacityHeight", surfaces)
        self.assertNotIn("gcmSetDisplayBuffer", surfaces)
        self.assertIn("videoModeHandoffStrategy", configure)
        self.assertIn("ConfigureThenRegisterAdopted", configure)
        self.assertIn("RegisterThenConfigureRuntime", self.policy)
        self.assertIn("RetainAdopted", self.policy)
        self.assertIn("target_buffers", configure)
        self.assertIn("target_configure", configure)

    def test_framepacked_bridge_and_partial_restore_keep_live_pairs(self):
        configure = self.device[
            self.device.index("bool RsxRenderDevice::configureVideo()"):
            self.device.index("bool RsxRenderDevice::restoreVideoMode()")
        ]
        self.assertLess(
            configure.index("registerRuntime(1280, 720)"),
            configure.index("configure(VIDEO_RESOLUTION_720"),
        )
        confirmation = configure.rindex("videoState observedState")
        completion = configure.rindex('completeTransition("complete"')
        self.assertLess(confirmation, completion)
        self.assertIn("for (RsxDisplayBufferHandle& buffer", configure)
        self.assertIn("preferAdopted", self.device)
        self.assertIn("!Renderer::canRepresent(runtimeCapacity, original)", self.device)

    def test_final_rpcs3_transition_and_restore_passed(self):
        runtime = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(runtime["passed"])
        self.assertEqual(runtime["startup_mode"], [1280, 720])
        self.assertEqual(runtime["target_mode"], [1920, 1080])
        self.assertEqual(runtime["planned_pitch_bytes"], 7680)
        self.assertEqual(runtime["planned_capacity_height"], 1080)
        self.assertEqual(runtime["transition_phase"], "complete")
        self.assertEqual(runtime["missed_slots"], 0)
        self.assertEqual(runtime["restored_mode"], [1280, 720])
        self.assertEqual(runtime["restore_pitch_bytes"], 7680)

    def test_source_identity_and_physical_boundary_are_exact(self):
        identity = self.evidence["source_identity"]["transition_policy"]
        self.assertEqual(identity["bytes"], 3842)
        self.assertEqual(
            identity["sha256"],
            "4b3ef4691ad83bf87d2216571ecb0ac8e50c75e615fb03a13e2064c76abda1ee",
        )
        self.assertIn("videoModeHandoffStrategy", self.policy)
        checkpoint = self.evidence["current_hardware_checkpoint"]
        package = ROOT / checkpoint["package"]
        self.assertEqual(package.stat().st_size, checkpoint["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            checkpoint["sha256"],
        )
        self.assertTrue(checkpoint["unchanged"])
        self.assertTrue(checkpoint["wp625_handoff_trace_pending"])
        self.assertFalse(checkpoint["wp655_game_package_created"])
        physical = self.evidence["physical_observation"]
        self.assertFalse(physical["is_wp625_handoff_trace"])
        self.assertFalse(physical["localizes_exact_failure_call"])


if __name__ == "__main__":
    unittest.main()
