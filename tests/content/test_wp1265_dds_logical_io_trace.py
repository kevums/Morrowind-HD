import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1265-ps3-dds-logical-io-trace.patch").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-dds-logical-io-trace-wp1265.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-dds-logical-io-trace-rpcs3-wp1265.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-dds-logical-io-trace-rpcs3-wp1265.ps1").read_text(encoding="utf-8")


class Wp1265DdsLogicalIoTraceTests(unittest.TestCase):
    def test_trace_correlates_stream_bounds_logical_ops_and_archive_reads(self):
        self.assertIn("OPENMW_PS3_WP1265_DDS_STREAM schema=1", PATCH)
        self.assertIn("origin=%llu length=%u buffer_bytes=%u", PATCH)
        self.assertIn("OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1", PATCH)
        self.assertIn("requested=%u buffered=%u returned=%u", PATCH)
        self.assertIn("OPENMW_PS3_WP1265_DDS_LOGICAL_SEEK schema=1", PATCH)
        self.assertIn("total_us=%llu stream=%u", PATCH)

    def test_trace_is_dds_scoped_and_bounded(self):
        self.assertIn("mPs3Route == 1u", PATCH)
        self.assertIn("mPs3StreamId <= 256u", PATCH)
        self.assertIn("sequence <= 1024u", PATCH)
        self.assertIn("sPs3DdsLogicalOperations", PATCH)

    def test_diagnostic_does_not_change_buffer_or_payload_policy(self):
        self.assertNotIn("char mBuffer[16384]", PATCH)
        self.assertNotIn("std::istringstream", PATCH)
        self.assertNotIn("sPs3DdsStreamBufferBytes", PATCH)
        self.assertNotIn("candidate_set", PATCH)

    def test_build_uses_the_reversible_seventh_layer(self):
        self.assertIn("EXTRA7_APPLY_SCRIPT", BUILD)
        self.assertIn("wp1265-ps3-dds-logical-io-trace.patch", BUILD)
        self.assertIn("OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1", BUILD)

    def test_runner_requires_exact_control_behavior_and_correctness(self):
        self.assertIn("$ddsSharedCalls -eq 229", RUN)
        self.assertIn("$ddsSharedBytes -eq 1240544", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("dds_repeated_archive_bytes", RUN)
        self.assertIn("dds_seeks_within_buffered_window", RUN)
        self.assertIn("[switch] $AnalyzeExisting", RUN)

    def test_stage_and_runner_make_no_hardware_claim(self):
        for text in (STAGE, RUN):
            self.assertIn("archive_reader_behavior_changed = $false", text)
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)

    def test_report_records_request_shape_when_present(self):
        report_path = ROOT / "reports/renderer/wp1265-dds-logical-io-trace.json"
        if not report_path.exists():
            self.skipTest("WP1265 report is written after RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1265-DDS-LOGICAL-IO-TRACE")
        self.assertEqual(report["status"], "diagnostic_complete")
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
