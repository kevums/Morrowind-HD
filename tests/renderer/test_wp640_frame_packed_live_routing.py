import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp640FramePackedLiveRoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = (ROOT / "platform/ps3/renderer/StereoDrawRoutingPolicy.hpp").read_text()
        cls.packet = (ROOT / "platform/ps3/renderer/NativeWorldBackend.hpp").read_text()
        cls.extractor = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text()
        cls.lowering = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text()
        cls.backend_hpp = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp").read_text()
        cls.backend_cpp = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text()
        cls.device_hpp = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text()
        cls.device_cpp = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text()
        cls.binding = (ROOT / "platform/ps3/input/GameplayConfigurationBinding.hpp").read_text()
        cls.bootstrap = (ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp").read_text()
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp640-frame-packed-live-routing.patch"
        ).read_text()
        cls.evidence = json.loads(
            (ROOT / "reports/renderer/wp640-frame-packed-live-routing.json").read_text()
        )

    def test_osg_viewport_and_scissor_reach_native_packet(self):
        self.assertIn("NativeViewport viewport", self.packet)
        self.assertIn("NativeScissor scissor", self.packet)
        self.assertIn("osg::StateAttribute::VIEWPORT", self.extractor)
        self.assertIn("osg::StateAttribute::SCISSOR", self.extractor)
        self.assertIn("draw.viewport = viewport", self.extractor)
        self.assertIn("draw.scissor = scissor", self.extractor)
        self.assertIn("packet.viewport = draw.viewport", self.lowering)
        self.assertIn("packet.scissor = draw.scissor", self.lowering)

    def test_policy_is_exact_and_fail_closed(self):
        for token in (
            "Perspective,",
            "StereoDrawKind::FixedUi",
            "NativeDrawTarget::LeftEye",
            "NativeDrawTarget::RightEye",
            "viewport.width == width",
            "viewport.height == height",
            "plan.routeCount = 2",
            "mapEyeScissor",
        ):
            self.assertIn(token, self.policy)

    def test_backend_binds_real_eye_surfaces(self):
        for token in (
            "configureFramePackedRouting",
            "submitRouted",
            "bindDrawTarget",
            "bindSurface",
            "std::array<RsxDrawSurface, 2>",
            "rsxSetSurface(mContext, &surface)",
            "routeFramePackedDraw",
            "uiEyeDuplications",
        ):
            self.assertIn(token, self.backend_hpp + self.backend_cpp)

    def test_frame_lifecycle_is_logical_720_and_physical_1470(self):
        for token in (
            "clearStereoEyeTargets",
            "compositeFramePackedEyeTargets",
            "Layout.eyes[0].height",
            "FramePackedBlankingColor",
            "drawCompositionQuad(mEyeTargets[eye], 0, false)",
        ):
            self.assertIn(token, self.device_hpp + self.device_cpp)
        self.assertIn("surface.height = layout.logicalHeight", self.device_cpp)
        contract = self.evidence["display_contract"]["frame_packed_profile"]
        self.assertEqual(contract["physical_surface"], [1280, 1470])
        self.assertEqual(contract["logical_openmw_surface"], [1280, 720])
        self.assertEqual(contract["blanking_rows_inclusive"], [720, 749])
        routing = self.evidence["draw_routing"]
        self.assertTrue(routing["stereo_culled_fixed_ui_targets_each_eye_once"])
        self.assertFalse(routing["backend_eye_translation_added_to_ui"])

    def test_pre_game_selection_reaches_device_and_openmw(self):
        for token in (
            "GameplayPresentationConfiguration",
            "displayProfile",
            "stereoDepthStep",
        ):
            self.assertIn(token, self.binding)
        self.assertIn("runtime.device.setDisplayProfile", self.bootstrap)
        for token in (
            "GameplayConfigurationBinding ps3Binding",
            "Renderer::isStereo",
            "stereoDepthScale",
            "settings.mMultiview = false",
            "useCustomView = false",
            "setSplitStereoAutoAdjustAspectRatio(false)",
            "if (!nativeStereo)",
            "disableStereoForNode(guiRoot)",
        ):
            self.assertIn(token, self.overlay)

    def test_wp625_package_is_not_replaced(self):
        package = ROOT / (
            "artifacts/updates/wp625-v1.17-handoff-stage-diagnostic/"
            "openmw-ps3-wp625-v1.17-handoff-stage-diagnostic-update.gnpdrm.pkg"
        )
        self.assertTrue(package.is_file())
        self.assertEqual(package.stat().st_size, 20_738_448)
        checkpoint = self.evidence["current_hardware_checkpoint"]
        self.assertTrue(checkpoint["unchanged"])
        self.assertTrue(checkpoint["wp625_handoff_trace_pending"])
        self.assertFalse(checkpoint["wp640_package_created"])


if __name__ == "__main__":
    unittest.main()
