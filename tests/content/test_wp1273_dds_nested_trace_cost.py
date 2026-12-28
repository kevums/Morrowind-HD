import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1273-ps3-dds-nested-trace-cost.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-dds-nested-trace-cost-wp1273.sh"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-dds-nested-trace-cost-nativepack-wp1273.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-dds-nested-trace-cost-rpcs3-wp1273.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-dds-nested-trace-cost-rpcs3-wp1273.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-dds-logical-trace-cost-rpcs3-wp1272.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1273-dds-nested-trace-cost.json").read_text(
        encoding="utf-8"
    )
)


class Wp1273DdsNestedTraceCostTests(unittest.TestCase):
    def test_shared_trace_cost_is_measured_inside_header_and_payload_reads(self):
        self.assertIn("unsigned* traceUs", PATCH)
        self.assertIn("beforeSharedTrace", PATCH)
        self.assertIn("afterSharedTrace", PATCH)
        self.assertIn("mPs3HeaderSharedTraceUs", PATCH)
        self.assertIn("mPs3PayloadSharedTraceUs", PATCH)
        self.assertIn("operation=1", PATCH)
        self.assertIn("operation == 2u", PATCH)

    def test_cost_records_are_deferred_until_stream_destruction(self):
        marker = PATCH.index("OPENMW_PS3_WP1273_DDS_NESTED_TRACE_COST schema=1")
        read = PATCH.index("Ps3LogicalTraceClock::time_point traceStart")
        self.assertLess(marker, read)
        self.assertIn("if (mPs3Route == 1u && mPs3StreamId <= 256u)", PATCH)
        self.assertIn("mPs3HeaderTraceCaptured", PATCH)
        self.assertIn("mPs3PayloadTraceCaptured", PATCH)

    def test_diagnostic_preserves_archive_and_decoder_policy(self):
        self.assertNotIn("ReaderWriterDDS.cpp", PATCH)
        self.assertNotIn("sPs3DefaultStreamBufferBytes =", PATCH)
        self.assertNotIn("mFilePosition += requested", PATCH)
        self.assertIn("archive_request_shape_changed = $false", STAGE)
        self.assertIn("dds_decoder_read_schedule_changed = $false", STAGE)
        self.assertIn("dds_decoder_output_contract_changed = $false", STAGE)

    def test_eleventh_build_layer_and_fourteenth_package_marker_exist(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA11_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn("extra11_applied", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA14_MARKER", BASE_PACKAGE)
        self.assertIn("wp1273-ps3-dds-nested-trace-cost.patch", BUILD)
        self.assertIn("build-openmw-dds-logical-trace-cost-wp1272.sh", BUILD)

    def test_package_and_stage_are_identity_locked_diagnostics(self):
        self.assertIn(
            "82c1dc980b2739dcade53b43114fd48fe6ef63165c46e620ec3c30d78ab24e32",
            PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA14_MARKER", PACKAGE)
        self.assertIn("489d28527afd5e2d4b06afecff1843919b466e70d5e5c20b2a5cf98b1be500dd", STAGE)
        self.assertIn("WP-1273-DDS-NESTED-TRACE-COST", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runner_subtracts_both_nested_trace_layers(self):
        self.assertIn("$costMatches.Count -eq 512", RUNNER)
        self.assertIn("$expectedSampleStreams = @(192,193,194", RUNNER)
        self.assertIn("$headerCoreAdjustedUs = $headerCoreRawUs - $headerSharedTraceUs", RUNNER)
        self.assertIn("$payloadAdjustedUs = $payloadRawUs - $payloadTraceUs", RUNNER)
        self.assertIn("$ddsAdjustedUs = $ddsRawUs - $headerTraceUs - $payloadTraceUs", RUNNER)
        self.assertIn("nested_timing_accounting_passed", RUNNER)
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("work_package = $OutputWorkPackage", BASE_RUNNER)

    def test_report_supersedes_raw_core_interpretation(self):
        measurement = REPORT["measurement"]
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(measurement["nested_trace_cost_markers"], 512)
        self.assertEqual(measurement["header_shared_trace_us"], 23)
        self.assertEqual(measurement["header_core_adjusted_us"], 1939)
        self.assertEqual(measurement["payload_logical_trace_us"], 1808)
        self.assertEqual(measurement["payload_adjusted_us"], 3262)
        self.assertEqual(measurement["payload_outside_stream_us"], 1827)
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
