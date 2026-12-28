import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1264-ps3-dds-16k-stream-buffer.patch").read_text(
    encoding="utf-8"
)
BASE_BUILD = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text(encoding="utf-8")
BASE_PACKAGE = (ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-dds-16k-stream-buffer-wp1264.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-dds-16k-stream-buffer-rpcs3-wp1264.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-dds-16k-stream-buffer-rpcs3-wp1264.ps1").read_text(encoding="utf-8")


class Wp1264Dds16kStreamBufferTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_dds_scoped(self):
        self.assertIn("sPs3DdsStreamBufferBytes = 16384", PATCH)
        self.assertIn("sPs3DefaultStreamBufferBytes = 8192", PATCH)
        self.assertIn("mPs3Route == 1u ?", PATCH)
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("char mBuffer[16384]", PATCH)
        self.assertIn("char mBuffer[8192]", PATCH)

    def test_candidate_does_not_prebuffer_a_complete_dds(self):
        self.assertNotIn("std::istringstream", PATCH)
        self.assertNotIn("std::string bytes", PATCH)
        self.assertNotIn("512 * 1024", PATCH)
        self.assertNotIn("make_unique<char", PATCH)

    def test_seventh_layer_is_reversible_and_verified(self):
        for text in (BASE_BUILD, BASE_PACKAGE):
            self.assertIn("EXTRA7", text)
            self.assertIn("extra7_marker", text)
        self.assertIn("EXTRA7_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1264_DDS_STREAM_BUFFER schema=1", BUILD)

    def test_runner_requires_call_reduction_and_renderer_correctness(self):
        self.assertIn("$ddsCalls -lt 229", RUN)
        self.assertIn("$ddsBytes -le 1240544", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("fatal_lines -eq 0", RUN)
        self.assertIn("performance_gate_pending_replicates = $true", RUN)

    def test_stage_and_runner_make_no_hardware_claim(self):
        for text in (STAGE, RUN):
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)
            self.assertIn("candidate_set_changed = $false", text)
            self.assertIn("visual_policy_changed = $false", text)

    def test_report_records_decision_when_present(self):
        report_path = ROOT / "reports/renderer/wp1264-dds-16k-stream-buffer.json"
        if not report_path.exists():
            self.skipTest("WP1264 report is written after replicated RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1264-DDS-16K-STREAM-BUFFER")
        self.assertIn(report["decision"], {"accepted", "rejected"})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
