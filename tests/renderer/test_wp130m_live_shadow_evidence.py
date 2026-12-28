from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130m-live-shadow-handoff.json"
DEVICE_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
BACKEND_CPP = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
BACKEND_HPP = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.hpp"
REPLAY_CPP = ROOT / "platform" / "ps3" / "renderer" / "NativeWorldCaptureReplay.cpp"
CMAKE = ROOT / "platform" / "ps3" / "rsx" / "CMakeLists.txt"
CAPTURE_SCRIPT = ROOT / "scripts" / "capture-openmw-live-cull.sh"
ANALYZER = ROOT / "tools" / "analyze_shadow_capture_pair.py"


class LiveShadowEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.device = DEVICE_CPP.read_text(encoding="utf-8")
        cls.backend = BACKEND_CPP.read_text(encoding="utf-8")
        cls.backend_header = BACKEND_HPP.read_text(encoding="utf-8")
        cls.replay = REPLAY_CPP.read_text(encoding="utf-8")
        cls.cmake = CMAKE.read_text(encoding="utf-8")
        cls.capture_script = CAPTURE_SCRIPT.read_text(encoding="utf-8")
        cls.analyzer = ANALYZER.read_text(encoding="utf-8")

    def test_capture_retains_bounded_invocation_census_and_shadow_pair(self) -> None:
        capture = self.evidence["capture"]
        self.assertEqual(capture["total_invocations"], 10)
        self.assertEqual(capture["orthographic_invocations"], [2, 3])
        self.assertEqual(capture["shadow_base_fixture"]["packets"], 859)
        self.assertEqual(capture["shadow_second_fixture"]["triangles"], 68512)
        self.assertIn("OPENMW_PS3_CULL_INVOCATIONS", self.capture_script)
        self.assertIn("OPENMW_PS3_CULL_SHADOW_PREFIX", self.capture_script)

    def test_pair_reduction_is_exact_and_build_is_bound_to_base_hash(self) -> None:
        reduction = self.evidence["exact_pair_reduction"]
        self.assertTrue(reduction["resources_byte_identical"])
        self.assertTrue(reduction["packet_delta_finite"])
        self.assertTrue(reduction["reconstruction_exact"])
        self.assertEqual(reduction["projection_override"]["bits"], "0x3738eb75")
        self.assertEqual(reduction["model_view_add"]["bits"], "0x41f3d800")
        self.assertIn("resources_byte_identical", self.cmake)
        self.assertIn("file(SHA256", self.cmake)
        self.assertIn("base_fixture sha256", self.cmake)
        self.assertIn("PROJECTION_10_OFFSET = 812", self.analyzer)
        self.assertIn("MODEL_VIEW_11_OFFSET = 880", self.analyzer)

    def test_replay_accepts_only_finite_shadowalpha_shape(self) -> None:
        self.assertIn("shadowProgram && (packet.shadowTextureCount != 0", self.replay)
        self.assertIn("packet.lightCount != 0 || alphaTest != 1", self.replay)
        self.assertIn("std::fabs(packet.alphaRef - 0.5f)", self.replay)
        self.assertIn("packet.projection[10] = shadowDelta.projection10", self.replay)
        self.assertIn("packet.modelView[11] += shadowDelta.modelView11Add", self.replay)

    def test_native_backend_bounds_long_caster_submission(self) -> None:
        implementation = self.evidence["implementation"]
        self.assertTrue(implementation["native_context_callback_headroom"])
        self.assertEqual(implementation["shadow_microcode_binds_per_cascade"], 1)
        self.assertEqual(implementation["shadow_submission_stall_draws"], 64)
        self.assertIn("rsxContextCallback(mContext, SubmissionPacketHeadroomWords)",
                      self.backend)
        self.assertIn("ShadowSubmissionStallDraws = 64", self.backend_header)
        self.assertNotIn("rsxSetNopCommand(mContext, remainingWords + 1)", self.backend)

    def test_three_active_runs_complete_exact_workload(self) -> None:
        gate = self.evidence["active_gate"]
        runs = self.evidence["final_rpcs3_runs"]
        self.assertEqual(len(runs), 3)
        self.assertTrue(all(run["live_world_passed"] for run in runs))
        self.assertEqual(gate["shadow_passes"], 2)
        self.assertEqual(gate["shadow_draws"], 1718)
        self.assertEqual(gate["world_draws"], 232)
        self.assertEqual(gate["total_draws"], 1950)
        self.assertEqual(gate["draws_rejected"], 0)
        self.assertEqual(gate["shadow_nonwhite_pixels"], [19275, 19275, 0])
        self.assertEqual(gate["submission_stalls"], 26)
        self.assertEqual(gate["resource_retirements"], gate["resource_reclaims"])
        self.assertEqual(gate["rpcs3_fifo_errors"], 0)
        self.assertEqual(gate["rpcs3_vulkan_fatals"], 0)
        self.assertTrue(runs[0]["full_probe_passed"])

    def test_main_image_is_stable_without_claiming_map_identity_or_performance(self) -> None:
        verification = self.evidence["verification"]
        boundary = self.evidence["evidence_boundary"]
        self.assertEqual(verification["main_sample_hashes_matched"], "3/3")
        self.assertEqual(verification["main_image_hashes_matched"], "3/3")
        self.assertFalse(verification["cold_warm_shadow_map_identity_claimed"])
        self.assertTrue(boundary["live_shadow_maps_populated"])
        self.assertTrue(boundary["live_shadow_maps_sampled"])
        self.assertTrue(boundary["two_distinct_outdoor_cascades"])
        self.assertFalse(boundary["third_live_cascade"])
        self.assertFalse(boundary["visible_shadow_quality"])
        self.assertFalse(boundary["performance_claim"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])

    def test_rolling_update_is_local_two_file_delta(self) -> None:
        update = self.evidence["rolling_update"]
        self.assertEqual(update["label"], "wp130-v0.50-live-cascade-baseline")
        self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(update["package_bytes"], 5862384)
        self.assertFalse(update["redistributable"])


if __name__ == "__main__":
    unittest.main()
