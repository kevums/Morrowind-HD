import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1274-ps3-fused-payload-trace-cost.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-fused-payload-trace-cost-wp1274.sh"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-dds-read-phase-timing-wp1262.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-fused-payload-trace-cost-nativepack-wp1274.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-fused-payload-trace-cost-rpcs3-wp1274.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-fused-payload-trace-cost-rpcs3-wp1274.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-dds-nested-trace-cost-rpcs3-wp1273.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1274-fused-payload-trace-cost.json").read_text(
        encoding="utf-8"
    )
)


class Wp1274FusedPayloadTraceCostTests(unittest.TestCase):
    def test_existing_fused_payload_printf_cost_is_measured(self):
        self.assertIn("payloadTraceUs", PATCH)
        self.assertIn("ps3BeforePayloadTrace", PATCH)
        self.assertIn("ps3AfterPayloadTrace", PATCH)
        self.assertIn("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1", PATCH)
        self.assertIn("OPENMW_PS3_WP1274_FUSED_PAYLOAD_TRACE_COST schema=1", PATCH)

    def test_cost_record_is_emitted_after_payload_timing_closes(self):
        measured_print = PATCH.index("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1")
        deferred_print = PATCH.index("OPENMW_PS3_WP1274_FUSED_PAYLOAD_TRACE_COST schema=1")
        self.assertLess(measured_print, deferred_print)
        self.assertIn("@@ -1163", PATCH)
        self.assertIn("@@ -1706", PATCH)

    def test_diagnostic_preserves_payload_read_and_decoder_contract(self):
        self.assertNotIn("_istream.read((char*)imageData", PATCH)
        self.assertNotIn("requestedPayloadBytes =", PATCH)
        self.assertNotIn("sizeWithMipmaps =", PATCH)
        self.assertIn("archive_request_shape_changed = $false", STAGE)
        self.assertIn("dds_decoder_read_schedule_changed = $false", STAGE)
        self.assertIn("dds_decoder_output_contract_changed = $false", STAGE)

    def test_fourth_osg_layer_and_fifteenth_package_marker_exist(self):
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA4_PATCH", BASE_BUILD)
        self.assertIn("osg_extra4_marker", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA15_MARKER", BASE_PACKAGE)
        self.assertIn("wp1274-ps3-fused-payload-trace-cost.patch", BUILD)
        self.assertIn("build-openmw-dds-nested-trace-cost-wp1273.sh", BUILD)

    def test_package_and_stage_are_identity_locked_diagnostics(self):
        self.assertIn(
            "366e5620afed51ceb37edf17bf50dae1325aa7a631931baf65bc1965f417f661",
            PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA15_MARKER", PACKAGE)
        self.assertIn("10a80ab4e3c6ab47c6d7553ee4f79d89265811da06c59331746385036588a35a", STAGE)
        self.assertIn("WP-1274-FUSED-PAYLOAD-TRACE-COST", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runner_correlates_pairs_and_removes_payload_trace_cost(self):
        self.assertIn("$traceMatches.Count -eq 42", RUNNER)
        self.assertIn('$key = "${sample}:$request"', RUNNER)
        self.assertIn("$payloadFullyAdjustedUs = $nestedPayloadAdjustedUs - $payloadTraceUs", RUNNER)
        self.assertIn("$payloadOutsideStreamUs = $payloadFullyAdjustedUs - $payloadCoreAdjustedUs", RUNNER)
        self.assertIn("fused_payload_trace_timing_accounting_passed", RUNNER)
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("work_package = $OutputWorkPackage", BASE_RUNNER)

    def test_report_reclassifies_payload_after_removing_observer_cost(self):
        measurement = REPORT["measurement"]
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(measurement["fused_payload_trace_cost_markers"], 42)
        self.assertEqual(measurement["fused_payload_trace_cost_us"], 2064)
        self.assertEqual(measurement["payload_fully_adjusted_us"], 1759)
        self.assertEqual(measurement["payload_stream_core_us"], 1588)
        self.assertEqual(measurement["payload_outside_stream_us"], 171)
        self.assertEqual(measurement["dds_total_fully_adjusted_us"], 7833)
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
