from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130j-native-shadow-cascades.json"
DEVICE_HPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.hpp"
DEVICE_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
BACKEND_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
SINK_CPP = ROOT / "platform" / "ps3" / "osg" / "OsgNativeResourceSink.cpp"
SHADOW_VERTEX = ROOT / "platform" / "ps3" / "shader_pack" / "sources" / "shadow_alpha.vcg"
SHADOW_FRAGMENT = ROOT / "platform" / "ps3" / "shader_pack" / "sources" / "shadow_alpha.fcg"
PROBE = ROOT / "platform" / "ps3" / "rsx" / "probe_main.cpp"


class NativeShadowCascadeEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.device_hpp = DEVICE_HPP.read_text(encoding="utf-8")
        cls.device_cpp = DEVICE_CPP.read_text(encoding="utf-8")
        cls.backend = BACKEND_CPP.read_text(encoding="utf-8")
        cls.sink = SINK_CPP.read_text(encoding="utf-8")
        cls.shadow_vertex = SHADOW_VERTEX.read_text(encoding="utf-8")
        cls.shadow_fragment = SHADOW_FRAGMENT.read_text(encoding="utf-8")
        cls.probe = PROBE.read_text(encoding="utf-8")

    def test_three_targets_and_native_caster_route_are_locked(self) -> None:
        implementation = self.evidence["implementation"]
        self.assertEqual(implementation["native_targets"], 3)
        self.assertTrue(implementation["target_storage_distinct"])
        self.assertEqual(implementation["fixed_alpha_cutoff"], 0.5)
        self.assertFalse(implementation["dynamic_alpha_ref_supported"])
        self.assertTrue(implementation["unsupported_alpha_ref_fails_closed"])
        self.assertFalse(implementation["untextured_caster_fallback_supported"])
        self.assertIn("std::array<RenderTarget, 3> mShadowTargets", self.device_hpp)
        self.assertIn("runNativeShadowCascadeProbe", self.device_cpp)
        self.assertIn("beginShadowCascade", self.backend)
        self.assertIn("submitShadowCaster", self.backend)
        self.assertIn("GCM_FUNC_MIN", self.backend)
        self.assertIn("std::fabs(packet.alphaRef - 0.5f)", self.backend)
        self.assertIn("ShaderPack::ProgramId::ShadowAlpha", self.sink)

    def test_color_depth_and_alpha_noop_contract_are_locked(self) -> None:
        self.assertIn("shadowDepth = saturate", self.shadow_vertex)
        self.assertIn("float coverage = step(0.5, alpha);", self.shadow_fragment)
        self.assertIn("lerp(1.0, shadowDepth, coverage)", self.shadow_fragment)
        self.assertIn("rsxSetDepthTestEnable(mContext, GCM_FALSE)", self.backend)
        self.assertIn("rsxSetDepthWriteEnable(mContext, GCM_FALSE)", self.backend)
        self.assertIn("target.colorOffset", self.device_cpp)

    def test_rpcs3_samples_prove_distinct_alpha_cutout_maps(self) -> None:
        result = self.evidence["synthetic_caster_probe"]
        self.assertTrue(result["passed"])
        self.assertEqual(result["cascade_passes"], 3)
        self.assertEqual(result["caster_draws"], 3)
        self.assertEqual(result["draws_rejected"], 0)
        self.assertEqual(len(set(result["map_offsets"])), 3)
        self.assertEqual(result["transparent_samples"], ["0xffffffff"] * 3)
        self.assertEqual(result["opaque_samples"],
                         ["0xff333333", "0xff808080", "0xffcccccc"])
        self.assertEqual(len(set(result["map_fnv1a64"])), 3)
        self.assertIn("OPENMW_PS3_SHADOW_CASCADE_RESULT", self.probe)
        self.assertEqual(self.evidence["runtime"]["guest_failures"], 0)

    def test_live_handoff_is_not_overclaimed(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["distinct_native_shadow_targets"])
        self.assertTrue(boundary["distinct_synthetic_cascade_contents"])
        self.assertFalse(boundary["live_outdoor_caster_traversal"])
        self.assertFalse(boundary["live_producer_to_world_handoff_certified"])
        self.assertFalse(boundary["distinct_outdoor_cascades"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])
        self.assertFalse(boundary["performance_claim"])
        self.assertTrue(self.evidence["runtime"]["producer_only_build"])
        self.assertFalse(self.evidence["runtime"]["live_world_fixture_embedded"])
        self.assertTrue(self.evidence["open_issue"]["repeatable"])

    def test_rolling_update_stays_minimal(self) -> None:
        update = self.evidence["rolling_update"]
        self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(update["label"], "wp130-v0.35-shadow-cascades")


if __name__ == "__main__":
    unittest.main()
