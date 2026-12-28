import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class PresentationFilterHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cpu_display = (ROOT / "platform/ps3/frontend/Ps3CpuDisplay.cpp").read_text(encoding="utf-8")
        cls.context = (ROOT / "platform/ps3/rsx/RsxContext.hpp").read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(encoding="utf-8")
        cls.policy = (ROOT / "platform/ps3/renderer/PresentationFilterPolicy.cpp").read_text(encoding="utf-8")
        cls.pregame = (ROOT / "platform/ps3/input/PreGameInput.cpp").read_text(encoding="utf-8")
        cls.report = (ROOT / "reports/dependencies/wp615-presentation-filter-handoff.md").read_text(encoding="utf-8")
        cls.evidence = json.loads((ROOT / "reports/dependencies/wp615-presentation-filter-handoff.json").read_text(encoding="utf-8"))

    def test_live_scanout_allocations_transfer_with_context(self) -> None:
        release = self.cpu_display[self.cpu_display.index("Rsx::RsxContextHandle Ps3CpuDisplay::releaseRsxContext") :]
        release = release[: release.index("void Ps3CpuDisplay::shutdown")]
        self.assertIn("handle.displayBuffers[index]", release)
        self.assertIn("frame = {};", release)
        self.assertNotIn("releaseFrameBuffers();", release)
        self.assertIn("displayBuffersReady", self.context)
        self.assertIn("displayBufferStateValid", self.context)

    def test_renderer_reuses_or_safely_replaces_display_buffers(self) -> None:
        surfaces = self.device[self.device.index("bool RsxRenderDevice::allocateSurfaces") :]
        surfaces = surfaces[: surfaces.index("bool RsxRenderDevice::allocateRenderTarget")]
        self.assertIn("adoptedBuffersReusable", surfaces)
        self.assertIn("mAdoptedDisplayBuffers[index].address", surfaces)
        self.assertIn("mReusedPreGameDisplayBuffers = adoptedBuffersReusable", surfaces)
        self.assertNotIn("rsxFree(buffer.address)", surfaces)
        configure = self.device[self.device.index("bool RsxRenderDevice::configureVideo") :]
        configure = configure[: configure.index("bool RsxRenderDevice::restoreVideoMode")]
        self.assertLess(configure.index("gcmSetDisplayBuffer"), configure.index("rsxFree(buffer.address)"))

    def test_disabled_filter_returns_before_all_rsx_state(self) -> None:
        apply_filter = self.device[self.device.index("bool RsxRenderDevice::applyPresentationFilter") :]
        apply_filter = apply_filter[: apply_filter.index("bool RsxRenderDevice::present")]
        off_return = apply_filter.index("zero-draw, zero-copy disabled path")
        self.assertLess(off_return, apply_filter.index("setSurface(mRenderIndex)"))
        self.assertLess(off_return, apply_filter.index("rsxDrawVertexArray"))
        geometry = self.device[self.device.index("bool RsxRenderDevice::initializePresentationFilterGeometry") :]
        geometry = geometry[: geometry.index("bool RsxRenderDevice::initializeTextureProbe")]
        self.assertLess(geometry.index("PresentationFilterMode::Off"), geometry.index("rsxMemalign"))

    def test_frame_packed_policy_excludes_hdmi_gap(self) -> None:
        self.assertIn("stereoLayoutPlan(displayProfile)", self.policy)
        self.assertIn("layout.eyes", self.policy)
        contract = self.evidence["presentation_filter_contract"]["frame_packed_720p"]
        self.assertEqual(contract["eye_regions"][0]["y"], 0)
        self.assertEqual(contract["eye_regions"][1]["y"], 750)
        self.assertEqual(contract["excluded_gap"], {"y": 720, "height": 30})
        self.assertEqual(contract["intermediate_copies_per_frame"], 0)

    def test_filter_persistence_uses_legacy_zero_bits(self) -> None:
        self.assertIn("PresentationFilterShift = 4U", self.pregame)
        self.assertIn("PresentationFilterMask = 0x30U", self.pregame)
        persistence = self.evidence["persistence"]
        self.assertEqual(persistence["record_version"], 1)
        self.assertEqual(persistence["record_bytes"], 16)
        self.assertEqual(persistence["legacy_v1_records_decode_as"], "off")

    def test_report_preserves_hardware_acceptance_boundary(self) -> None:
        acceptance = self.evidence["hardware_acceptance"]
        self.assertTrue(acceptance["required_now"])
        self.assertFalse(acceptance["title_menu_handoff_confirmed"])
        self.assertFalse(acceptance["xmb_osk_confirmed"])
        self.assertIn("Real-PS3 acceptance check", self.report)


if __name__ == "__main__":
    unittest.main()
