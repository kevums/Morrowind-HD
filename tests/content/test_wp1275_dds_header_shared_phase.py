import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1275-ps3-dds-header-shared-phase.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-dds-header-shared-phase-wp1275.sh"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-dds-header-shared-phase-nativepack-wp1275.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-dds-header-shared-phase-rpcs3-wp1275.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-dds-header-shared-phase-rpcs3-wp1275.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-fused-payload-trace-cost-rpcs3-wp1274.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1275-dds-header-shared-phase.json").read_text(
        encoding="utf-8"
    )
)


class Wp1275DdsHeaderSharedPhaseTests(unittest.TestCase):
    def test_shared_read_reuses_existing_phase_boundaries(self):
        for field in ("lockUs", "openUs", "seekUs", "readUs", "residualUs", "totalUs"):
            self.assertIn(f"breakdown->{field} += {field}", PATCH)
        self.assertIn("Ps3SharedReadBreakdown", PATCH)
        self.assertIn("repositionedCalls", PATCH)

    def test_accumulation_happens_after_the_timed_interval(self):
        timing_end = PATCH.index("const std::uint64_t totalUs = elapsedUs(start, end)")
        accumulation = PATCH.index("breakdown->lockUs += lockUs")
        self.assertLess(timing_end, accumulation)
        self.assertIn("mPs3HeaderSharedBreakdown = mPs3CurrentSharedBreakdown", PATCH)

    def test_output_is_deferred_until_stream_destruction(self):
        marker = PATCH.index("OPENMW_PS3_WP1275_DDS_HEADER_SHARED_PHASE schema=1")
        snapshot = PATCH.index("mPs3HeaderSharedBreakdown = mPs3CurrentSharedBreakdown")
        self.assertLess(marker, snapshot)
        self.assertIn("if (mPs3HeaderTraceCaptured)", PATCH)

    def test_twelfth_openmw_layer_and_sixteenth_package_marker_exist(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA12_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA12_MARKER", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA16_MARKER", BASE_PACKAGE)
        self.assertIn("wp1275-ps3-dds-header-shared-phase.patch", BUILD)

    def test_package_and_stage_are_identity_locked_diagnostics(self):
        self.assertIn(
            "825edd1c40eddf593a285702082257519c8bc3f8fa885b3ab6668ed67b777935",
            PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA16_MARKER", PACKAGE)
        self.assertIn("7ad7589487c35cc1cd6f1ed3f2fa3c51e8c0df00eb1f783363817a306a43e40e", STAGE)
        self.assertIn("WP-1275-DDS-HEADER-SHARED-PHASE", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runner_requires_exact_stream_and_phase_accounting(self):
        self.assertIn("$phaseMatches.Count -eq 256", RUNNER)
        self.assertIn("$stream -gt 256", RUNNER)
        self.assertIn("$totalUs -ne ($lockUs + $openUs + $seekUs + $readUs + $residualUs)", RUNNER)
        self.assertIn("$sampleStreams.Count -eq 42", RUNNER)
        self.assertIn("$sampleTotalUs -le $headerCoreAdjustedUs", RUNNER)
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("work_package = $OutputWorkPackage", BASE_RUNNER)

    def test_report_identifies_read_then_seek_as_the_shared_read_cost(self):
        measurement = REPORT["measurement"]
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(measurement["sample_shared_total_us"], 1601)
        self.assertEqual(measurement["sample_read_us"], 1153)
        self.assertEqual(measurement["sample_seek_us"], 336)
        self.assertEqual(measurement["header_stream_core_adjusted_us"], 1783)
        self.assertEqual(measurement["header_stream_remainder_us"], 182)
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
