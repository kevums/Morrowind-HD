from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "renderer" / "wp130i-live-world-replay.json"
BACKEND = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
SHADER = ROOT / "platform" / "ps3" / "shader_pack" / "sources" / "world_lit.fcg"


class LiveWorldReplayEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.backend = BACKEND.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.shader = SHADER.read_text(encoding="utf-8")

    def test_capture_is_complete_bounded_and_cache_only(self) -> None:
        evidence = self.evidence
        self.assertEqual(evidence["work_package"], "WP-130I")
        self.assertEqual(evidence["status"], "rpcs3_live_world_replay_complete")
        self.assertTrue(evidence["supersession"]["historical_single_execution_valid"])
        self.assertFalse(evidence["supersession"]["stable_runtime_baseline"])
        self.assertEqual(evidence["supersession"]["superseded_by"], "WP-130K / ADR 0020")
        capture = evidence["capture"]
        self.assertEqual(capture["perspective_draws"], 280)
        self.assertEqual(capture["orthographic_draws"], 0)
        self.assertEqual(capture["geometry_records"], 168)
        self.assertEqual(capture["texture_records"], 99)
        self.assertEqual(capture["packets"], 280)
        self.assertEqual(capture["triangles"], 21795)
        self.assertEqual(capture["fixture_bytes"], 6639332)
        self.assertTrue(capture["cache_only"])
        self.assertFalse(capture["bethesda_assets_tracked"])

        format_contract = evidence["capture_format"]
        self.assertEqual(format_contract["magic"], "OMWPS3LW")
        self.assertEqual(format_contract["byte_order"], "little_endian")
        self.assertEqual(format_contract["maximum_packet_records"], 4096)
        self.assertTrue(format_contract["trailing_data_rejected"])
        self.assertTrue(format_contract["partial_uploads_released_on_failure"])

        tracked = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z"],
            check=True,
            stdout=subprocess.PIPE,
        ).stdout.split(b"\0")
        self.assertFalse(any(path.endswith(b"census-office-live-world.bin") for path in tracked))

    def test_host_and_native_replay_counts_match(self) -> None:
        host = self.evidence["host_replay"]
        native = self.evidence["native_replay"]
        self.assertTrue(host["passed"])
        self.assertTrue(native["passed"])
        self.assertEqual(host["geometry_uploads"], native["geometry_uploads"])
        self.assertEqual(host["texture_uploads"], native["texture_uploads"])
        self.assertEqual(host["packets_submitted"], native["draws_submitted"])
        self.assertEqual(host["triangles_submitted"], 21795)
        self.assertEqual(native["draws_rejected"], 0)
        self.assertEqual(native["submission_flushes"], 8)
        self.assertEqual(native["packet_boundary_rotations"], 8)
        self.assertEqual(native["resource_retirements"], native["retirement_reclaims"])
        self.assertEqual(native["retirement_stalls"], 0)
        self.assertGreater(native["non_clear_samples"], 40)
        self.assertEqual(native["allocated_geometry_after"], 0)
        self.assertEqual(native["allocated_texture_after"], 0)

    def test_shadow_exception_is_probe_only_and_fifo_is_bounded(self) -> None:
        shadow = self.evidence["shadow_boundary"]
        self.assertTrue(shadow["consumer_handoff_resolved"])
        self.assertFalse(shadow["caster_pass_present"])
        self.assertEqual(shadow["probe_shadow_contribution"], 0.0)
        self.assertEqual(shadow["production_default_shadow_contribution"], 1.0)
        self.assertIn("float shadowContribution;", self.shader)
        self.assertIn("shadowing = lerp(1.0, shadowing, shadowContribution);", self.shader)
        self.assertIn("bool shadowSamplingEnabled", self.backend)
        self.assertIn("probeFrame, false", self.device)
        self.assertIn("SubmissionFlushDraws", self.backend)
        self.assertIn("SubmissionPacketHeadroomWords", self.backend)

    def test_claim_boundary_stays_explicit(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["complete_named_interior_replay"])
        self.assertFalse(boundary["live_in_process_gameplay_loop"])
        self.assertFalse(boundary["distinct_shadow_cascades"])
        self.assertFalse(boundary["frame_packed_stereo"])
        self.assertFalse(boundary["physical_console"])
        self.assertFalse(boundary["performance_claim"])
        self.assertEqual(self.evidence["runtime"]["guest_failures"], 0)
        self.assertEqual(self.evidence["rolling_update"]["payload_files"],
                         ["PARAM.SFO", "USRDIR/EBOOT.BIN"])


if __name__ == "__main__":
    unittest.main()
