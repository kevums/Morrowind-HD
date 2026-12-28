from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp490-native-shadow-handoff.json"
ADR = ROOT / "docs" / "adr" / "0052-production-native-shadow-handoff.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp490-native-shadow-handoff.patch"
HANDOFF_HPP = ROOT / "platform" / "ps3" / "osg" / "OsgNativeShadowHandoff.hpp"
HANDOFF_CPP = ROOT / "platform" / "ps3" / "osg" / "OsgNativeShadowHandoff.cpp"
BRIDGE = ROOT / "platform" / "ps3" / "osg" / "OsgNativeWorldBridge.cpp"
BACKEND = ROOT / "platform" / "ps3" / "renderer" / "NativeWorldBackend.hpp"
DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
PROBE = ROOT / "platform" / "ps3" / "rsx" / "probe_main.cpp"


class NativeShadowHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.handoff_hpp = HANDOFF_HPP.read_text(encoding="utf-8")
        cls.handoff_cpp = HANDOFF_CPP.read_text(encoding="utf-8")
        cls.bridge = BRIDGE.read_text(encoding="utf-8")
        cls.backend = BACKEND.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.probe = PROBE.read_text(encoding="utf-8")

    def test_openmw_publication_is_exact_and_bounded(self) -> None:
        contract = self.evidence["production_handoff"]
        self.assertTrue(contract["exact_texture_identity"])
        self.assertEqual(contract["late_shadow_space_matrices_preserved"], 3)
        self.assertEqual(contract["max_published_views"], 4)
        self.assertTrue(contract["same_traversal_stereo_publications_remain_distinct"])
        self.assertIn("beginNativeShadowPublication(traversalNumber)", self.overlay)
        self.assertIn("publishNativeShadowUniform(traversalNumber", self.overlay)
        self.assertIn("publishNativeShadowCascade(traversalNumber", self.overlay)
        self.assertIn("MaxPublishedViews = 4", self.handoff_hpp)
        self.assertIn("selectedScore == draw.shadowBindings.size()", self.handoff_cpp)

    def test_rsx_device_owns_producer_consumer_ordering(self) -> None:
        graph = self.evidence["production_handoff"]["frame_graph_contract"]
        self.assertEqual(graph["fixed_native_targets"], 3)
        self.assertEqual((graph["target_width"], graph["target_height"]), (256, 256))
        self.assertTrue(graph["completed_passes_registered"])
        self.assertTrue(graph["incomplete_passes_discarded"])
        self.assertTrue(graph["missing_passes_receive_neutral_white_target"])
        self.assertIn("class NativeWorldFrameGraph", self.backend)
        self.assertIn("mFrameGraph.beginShadowCascade(request)", self.bridge)
        self.assertIn("prepareWorldDraw(augmented, mFrameGraph)", self.bridge)
        self.assertIn("rsxSetClearColor(mContext, 0xffffffffU)", self.device)
        self.assertIn("mNativeWorld.registerFrameTexture(request", self.device)

    def test_host_and_cell_gates_are_complete(self) -> None:
        host = self.evidence["host_gate"]
        cell = self.evidence["cell_gate"]
        self.assertEqual(host["configured_tests_passed"], host["configured_tests"])
        self.assertEqual(host["renderer_evidence_tests_passed"], 89)
        self.assertTrue(host["exact_wrapper_texture_identity_tested"])
        self.assertTrue(cell["shadow_technique_compiled"])
        self.assertTrue(cell["handoff_translation_unit_compiled"])
        self.assertTrue(cell["complete_openmw_target_linked"])
        self.assertEqual(len(cell["linked_symbols"]), 4)
        self.assertIn("Accepted for WP-490", self.adr)

    def test_schema12_gpu_probe_proves_frame_graph_and_neutral_slots(self) -> None:
        probe = self.evidence["rpcs3_probe"]
        shadow = probe["shadow_result"]
        self.assertEqual(probe["probe_schema"], 12)
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        for key in (
            "passed",
            "targets_distinct",
            "frame_textures_resolved",
            "production_frame_graph_passed",
            "neutral_fallback_passed",
            "shadow_shader_submitted",
            "alpha_cutout_passed",
            "cascade_depths_distinct",
        ):
            self.assertTrue(shadow[key])
        self.assertEqual(shadow["cascade_passes"], 3)
        self.assertEqual(shadow["caster_draws"], 3)
        self.assertEqual(shadow["draws_rejected"], 0)
        self.assertEqual(shadow["frame_texture_registrations"], 6)
        self.assertEqual(len(set(shadow["map_fnv1a64"])), 3)
        self.assertIn("schema=12", self.probe)
        self.assertIn("frame_graph=%u neutral=%u", self.probe)

    def test_rolling_and_complete_shell_boundaries_are_not_overclaimed(self) -> None:
        for update in self.evidence["rolling_baselines"].values():
            self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        shell = self.evidence["rpcs3_game_shell"]
        self.assertTrue(shell["exact_final_self_accepted"])
        self.assertEqual(shell["fatal_lines"], 0)
        self.assertTrue(shell["config_unchanged"])
        self.assertFalse(shell["native_frame_marker_observed"])
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["production_contract_linked"])
        self.assertTrue(boundary["native_frame_graph_gpu_probe_passed"])
        for key in (
            "complete_openmw_gameplay_frame_observed",
            "live_outdoor_shadow_observed_from_complete_shell",
            "shadow_quality_claim",
            "performance_claim",
            "frame_packed_stereo_gameplay",
            "physical_console",
        ):
            self.assertFalse(boundary[key])


if __name__ == "__main__":
    unittest.main()
