import pathlib
import json
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1272-ps3-dds-logical-trace-cost.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-dds-logical-trace-cost-wp1272.sh"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-dds-logical-trace-cost-nativepack-wp1272.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-dds-logical-trace-cost-rpcs3-wp1272.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-dds-logical-trace-cost-rpcs3-wp1272.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-fused-dds-header-read-rpcs3-wp1271.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1272-dds-logical-trace-cost.json").read_text(encoding="utf-8")
)


class Wp1272DdsLogicalTraceCostTests(unittest.TestCase):
    def test_existing_logical_marker_cost_is_measured(self):
        self.assertIn("Ps3LogicalTraceClock::now()", PATCH)
        self.assertIn("mPs3HeaderCoreUs", PATCH)
        self.assertIn("mPs3HeaderTraceUs", PATCH)
        self.assertIn("operation == 1u", PATCH)

    def test_cost_marker_is_deferred_until_stream_destruction(self):
        destructor = PATCH.index("ConstrainedFileStreamBuf::~ConstrainedFileStreamBuf()")
        marker = PATCH.index("OPENMW_PS3_WP1272_DDS_LOGICAL_TRACE_COST schema=1")
        read = PATCH.index("Ps3LogicalTraceClock::time_point traceStart")
        self.assertLess(destructor, marker)
        self.assertLess(marker, read)
        self.assertIn("mPs3HeaderTraceCaptured", PATCH)

    def test_diagnostic_preserves_archive_and_decoder_policy(self):
        self.assertNotIn("File::read(mFile", PATCH)
        self.assertNotIn("readAt(", PATCH)
        self.assertNotIn("mBuffer[", PATCH)
        self.assertNotIn("ReaderWriterDDS", PATCH)

    def test_tenth_build_layer_and_thirteenth_package_marker_exist(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA10_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn("extra10_applied", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA13_MARKER", BASE_PACKAGE)
        self.assertIn("wp1272-ps3-dds-logical-trace-cost.patch", BUILD)
        self.assertIn("build-openmw-fused-dds-header-read-wp1271.sh", BUILD)

    def test_package_and_stage_are_identity_locked_diagnostics(self):
        self.assertIn("5bc3f8c84c8ae19e7dc7f83b4e311752f5cf6ee5a54437f031222ab3f5c5e151", PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA13_MARKER", PACKAGE)
        self.assertIn("WP-1271-FUSED-DDS-HEADER-READ", STAGE)
        self.assertIn("WP-1272-DDS-LOGICAL-TRACE-COST", STAGE)
        self.assertIn("production_policy_changed = $false", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runner_correlates_and_subtracts_trace_cost(self):
        self.assertIn("$costMatches.Count -eq 256", RUNNER)
        self.assertIn("$expectedSampleStreams = @(192,193,194", RUNNER)
        self.assertIn("$adjustedMagicUs = $magicUs - $sampleTraceUs", RUNNER)
        self.assertIn("$sampleCoreUs -le $adjustedMagicUs", RUNNER)
        self.assertIn("logical_trace_cost_accounting_passed", RUNNER)
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)

    def test_report_records_observer_cost_and_next_bottleneck(self):
        measurement = REPORT["measurement"]
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(measurement["logical_trace_cost_markers"], 256)
        self.assertEqual(measurement["fused_header_samples"], 42)
        self.assertEqual(measurement["header_trace_us"], 2072)
        self.assertEqual(measurement["header_magic_adjusted_us"], 1928)
        self.assertEqual(measurement["dds_payload_us"], 5297)
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
