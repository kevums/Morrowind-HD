from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130k-fragment-handoff.json"
BACKEND_HPP = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.hpp"
BACKEND_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
DEVICE_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
WORLD_FRAGMENT = ROOT / "platform" / "ps3" / "shader_pack" / "sources" / "world_lit.fcg"
LOCK = ROOT / "config" / "shader-pack-lock.json"


class FragmentHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.backend_hpp = BACKEND_HPP.read_text(encoding="utf-8")
        cls.backend_cpp = BACKEND_CPP.read_text(encoding="utf-8")
        cls.device_cpp = DEVICE_CPP.read_text(encoding="utf-8")
        cls.world_fragment = WORLD_FRAGMENT.read_text(encoding="utf-8")
        cls.lock = json.loads(LOCK.read_text(encoding="utf-8"))

    def test_fragment_pool_is_bounded_and_epoch_owned(self) -> None:
        implementation = self.evidence["implementation"]
        self.assertEqual(implementation["retirement_epochs"], 3)
        self.assertEqual(implementation["fragment_variants_per_epoch"], 8)
        self.assertEqual(implementation["fragment_pool_bytes"], 3 * 8 * 2608)
        self.assertTrue(implementation["ninth_variant_fails_closed"])
        self.assertIn("MaxWorldFragmentVariants = 8", self.backend_hpp)
        self.assertIn("RetirementEpochCount> mWorldFragmentVariants", self.backend_hpp)
        self.assertIn("mWorldFragmentVariantCount >= variants.size()", self.backend_cpp)

    def test_epoch_owned_patch_and_retirement_barrier_are_locked(self) -> None:
        self.assertIn("patchFragmentConstant", self.backend_cpp)
        self.assertIn("fragmentConstantWord", self.backend_cpp)
        self.assertIn('__asm__ volatile("sync"', self.backend_cpp)
        self.assertIn("variant.microcode", self.backend_cpp)
        self.assertIn("epoch.inFlight || epoch.count != 0", self.backend_cpp)
        self.assertNotIn("currentRetirement.inFlight && currentRetirement.count == 0",
                         self.backend_cpp)

    def test_ps3_ambient_floor_uses_the_direct_fragment_route(self) -> None:
        self.assertIn("float3 ambientFloor", self.world_fragment)
        self.assertIn("max(lighting.xyz, ambientFloor)", self.world_fragment)
        self.assertIn("mAmbientFloor", self.backend_cpp)
        self.assertIn("mWorldFrameState.globalAmbient.data()", self.backend_cpp)
        self.assertIn("mWorldAmbientFloor", self.device_cpp)
        self.assertFalse(self.evidence["implementation"]["material_aware_ambient_floor"])

    def test_three_live_runs_pass_without_overclaiming_exact_pixels(self) -> None:
        runs = self.evidence["final_rpc3_runs"]
        self.assertEqual(len(runs), 3)
        self.assertTrue(all(run["shadow_cascades_passed"] for run in runs))
        self.assertTrue(all(run["live_world_passed"] for run in runs))
        self.assertTrue(all(run["non_clear_samples"] == 2304 for run in runs))
        self.assertEqual(len({run["image_hash"] for run in runs[1:]}), 1)
        self.assertNotEqual(runs[0]["image_hash"], runs[1]["image_hash"])
        self.assertFalse(self.evidence["verification"]["cold_warm_image_identity_claimed"])

    def test_shader_lock_and_rolling_update_are_exact(self) -> None:
        shader = self.evidence["shader_pack"]
        # This report certifies the historical WP130K pack instance.  The
        # rolling current lock may append later finite programs without
        # rewriting that emulator evidence.
        self.assertEqual(shader["embedded_bytes"], 17216)
        self.assertEqual(shader["fnv1a64"], "0xfb36431f021d349d")
        self.assertEqual(shader["fragment_ucode_bytes"], 8352)
        self.assertGreaterEqual(
            self.lock["embedded_artifact_bytes"], shader["embedded_bytes"]
        )
        self.assertEqual(shader["fragment_constants"], 32)
        update = self.evidence["rolling_update"]
        self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(update["label"], "wp130-v0.36-ambient-floor")

    def test_outdoor_and_hardware_boundaries_remain_open(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["same_process_shadow_then_visible_live_world"])
        self.assertFalse(boundary["live_shadow_maps_sampled"])
        self.assertFalse(boundary["live_outdoor_caster_traversal"])
        self.assertFalse(boundary["distinct_outdoor_cascades"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])
        self.assertFalse(boundary["performance_claim"])
        self.assertFalse(self.evidence["known_emulator_issue"]["production_shadow_path_affected"])


if __name__ == "__main__":
    unittest.main()
