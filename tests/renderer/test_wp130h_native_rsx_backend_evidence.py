from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130h-native-rsx-backend.json"
PROBE_MAIN = ROOT / "platform" / "ps3" / "rsx" / "probe_main.cpp"


class NativeRsxBackendEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.probe_main = PROBE_MAIN.read_text(encoding="utf-8")

    def test_backend_is_finite_and_fail_closed(self) -> None:
        evidence = self.evidence
        self.assertEqual(evidence["work_package"], "WP-130H")
        self.assertEqual(evidence["status"], "rpcs3_native_backend_complete")
        contract = evidence["contract"]
        self.assertEqual(contract["programs"], ["world_lit"])
        self.assertEqual(contract["geometry_slots"], 512)
        self.assertEqual(contract["texture_slots"], 256)
        self.assertEqual(contract["frame_texture_slots"], 8)
        self.assertTrue(contract["generation_checked_handles"])
        self.assertTrue(contract["out_of_range_indices_rejected"])

        probe = evidence["probe"]
        self.assertTrue(probe["passed"])
        self.assertTrue(probe["unknown_program_rejected"])
        self.assertTrue(probe["stale_handles_rejected"])
        self.assertEqual(probe["draws_submitted"], 1)
        self.assertEqual(probe["draws_rejected"], 2)

    def test_retirement_waits_for_rsx_and_reclaims_without_stall(self) -> None:
        retirement = self.evidence["retirement"]
        self.assertEqual(retirement["resources_queued"], 2)
        self.assertEqual(retirement["fences"], 2)
        self.assertEqual(retirement["resources_reclaimed"], 2)
        self.assertEqual(retirement["forced_stalls"], 0)
        self.assertGreater(retirement["geometry_bytes_before_reclaim"], 0)
        self.assertGreater(retirement["texture_bytes_before_reclaim"], 0)
        self.assertEqual(retirement["geometry_bytes_after_reclaim"], 0)
        self.assertEqual(retirement["texture_bytes_after_reclaim"], 0)

    def test_runtime_log_and_claim_boundary_match(self) -> None:
        runtime = self.evidence["runtime"]
        self.assertEqual(runtime["probe_schema"], 9)
        self.assertEqual(runtime["guest_failures"], 0)
        self.assertEqual(len(runtime["tty_sha256"]), 64)
        self.assertEqual(len(runtime["rpcs3_log_sha256"]), 64)
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_RESULT", self.probe_main)
        self.assertIn("retirement_stalls=%u", self.probe_main)
        self.assertIn("allocated_geometry_after=%llu", self.probe_main)
        self.assertIn("allocated_texture_after=%llu", self.probe_main)

        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["synthetic_triangle_only"])
        self.assertFalse(boundary["live_721_packet_replay"])
        self.assertFalse(boundary["distinct_shadow_cascades"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])
        self.assertFalse(boundary["performance_claim"])


if __name__ == "__main__":
    unittest.main()
