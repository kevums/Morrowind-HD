import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1263-ps3-shared-bsa-read-phase-timing.patch").read_text(
    encoding="utf-8"
)
BASE_BUILD = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text(encoding="utf-8")
BASE_PACKAGE = (ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-shared-bsa-read-phase-timing-wp1263.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-shared-bsa-read-phase-timing-nativepack-wp1263.sh").read_text(
    encoding="utf-8"
)
STAGE = (ROOT / "scripts/stage-shared-bsa-read-phase-timing-rpcs3-wp1263.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-shared-bsa-read-phase-timing-rpcs3-wp1263.ps1").read_text(encoding="utf-8")


class Wp1263SharedBsaReadPhaseTimingTests(unittest.TestCase):
    def test_routes_and_read_kinds_are_explicit(self):
        self.assertIn("file->mFileSize, 1u", PATCH)
        self.assertIn("file->mFileSize, 2u", PATCH)
        self.assertIn("mPs3Route, 1u", PATCH)
        self.assertIn("mPs3Route, 2u", PATCH)
        self.assertIn("unsigned mPs3Route = 0", PATCH)

    def test_shared_reader_probe_splits_io_phases_and_offsets(self):
        self.assertIn("OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1", PATCH)
        for field in (
            "position=%llu",
            "requested=%u",
            "bytes=%u",
            "repositioned=%u",
            "lock_us=%llu",
            "open_us=%llu",
            "seek_us=%llu",
            "read_us=%llu",
            "residual_us=%llu",
            "total_us=%llu",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("std::unique_lock<std::mutex>", PATCH)
        self.assertLess(PATCH.index("lock.unlock();"), PATCH.index("OPENMW_PS3_WP1263_SHARED_READ_PHASE"))
        self.assertIn("calls <= 256", PATCH)

    def test_sixth_diagnostic_layer_is_reversible_and_verified(self):
        for text in (BASE_BUILD, BASE_PACKAGE):
            self.assertIn("EXTRA6", text)
            self.assertIn("extra6_marker", text)
        self.assertIn("EXTRA6_APPLY_SCRIPT", BUILD)
        self.assertIn("WP1263_SHARED_READ_PHASE schema=1", PACKAGE)

    def test_runner_requires_accounting_and_renderer_correctness(self):
        self.assertIn("$entryAccounted -ne $total", RUN)
        self.assertIn("$ddsRefillCalls -ge 42", RUN)
        self.assertIn("$nifRefillCalls -gt 0", RUN)
        self.assertIn("[switch] $AnalyzeExisting", RUN)
        self.assertIn("[bool]$result.correctness_gate_passed", RUN)
        self.assertIn("$repositionedCalls -gt 0", RUN)
        self.assertIn("$sequentialCalls -gt 0", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("fatal_lines -eq 0", RUN)

    def test_stage_preserves_evidence_boundaries(self):
        self.assertIn("archive_reader_behavior_changed = $false", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("physical_ps3_evidence = $false", STAGE)
        self.assertIn("hardware_package_created = $false", RUN)
        self.assertIn("physical_ps3_evidence = $false", RUN)

    def test_report_records_measured_io_phase_when_present(self):
        report_path = ROOT / "reports/renderer/wp1263-shared-bsa-read-phase-timing.json"
        if not report_path.exists():
            self.skipTest("WP1263 report is written after RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1263-SHARED-BSA-READ-PHASE-TIMING")
        self.assertEqual(report["status"], "diagnostic_complete")
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])
        self.assertTrue(report["passed"])


if __name__ == "__main__":
    unittest.main()
