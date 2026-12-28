import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
OSG_PATCH = (ROOT / "overlays/openscenegraph-3.6.5/wp1262-ps3-dds-read-phase-timing.patch").read_text(
    encoding="utf-8"
)
ACTIVATION_PATCH = (ROOT / "overlays/openmw-0.51.0/wp1262-ps3-dds-read-phase-activation.patch").read_text(
    encoding="utf-8"
)
BASE_BUILD = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text(encoding="utf-8")
BASE_PACKAGE = (ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-dds-read-phase-timing-wp1262.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-dds-read-phase-timing-nativepack-wp1262.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-dds-read-phase-timing-rpcs3-wp1262.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-dds-read-phase-timing-rpcs3-wp1262.ps1").read_text(encoding="utf-8")


class Wp1262DdsReadPhaseTimingTests(unittest.TestCase):
    def test_osg_probe_splits_compressed_dds_reader_phases(self):
        self.assertIn("OPENMW_PS3_WP1262_DDS_READ_PHASE schema=1", OSG_PATCH)
        for field in (
            "options_us=%llu",
            "header_us=%llu",
            "classify_us=%llu",
            "layout_us=%llu",
            "alloc_us=%llu",
            "payload_us=%llu",
            "image_us=%llu",
            "alpha_us=%llu",
            "residual_us=%llu",
            "total_us=%llu",
        ):
            self.assertIn(field, OSG_PATCH)
        self.assertIn("thread_local Ps3DdsReadTiming", OSG_PATCH)
        self.assertIn('extern "C" void openmwPs3BeginDdsReadTiming', OSG_PATCH)
        self.assertIn('extern "C" void openmwPs3EndDdsReadTiming', OSG_PATCH)
        self.assertIn("ps3DdsElapsedUs(ps3AfterRead, ps3DdsEnd)", OSG_PATCH)

    def test_openmw_activation_is_scoped_and_exception_safe(self):
        self.assertIn("class Ps3DdsReadTimingScope", ACTIVATION_PATCH)
        self.assertIn("~Ps3DdsReadTimingScope()", ACTIVATION_PATCH)
        self.assertIn("mPs3Timing->mImageRequests + 1", ACTIVATION_PATCH)
        self.assertIn("mPs3Timing->mSample", ACTIVATION_PATCH)
        self.assertIn("ps3OsgTiming.mSample = ps3DistantSample", ACTIVATION_PATCH)
        self.assertIn("dds_decoder_behavior_changed = $false", STAGE)

    def test_fifth_diagnostic_layer_is_applied_and_verified(self):
        for text in (BASE_BUILD, BASE_PACKAGE):
            self.assertIn("EXTRA5", text)
            self.assertIn("extra5_marker", text)
        self.assertIn("EXTRA5_APPLY_SCRIPT", BUILD)
        self.assertIn("WP1262_DDS_READ_PHASE schema=1", BUILD)
        self.assertIn("WP1262_DDS_READ_PHASE schema=1", PACKAGE)

    def test_build_restores_all_authoritative_osg_and_openmw_outputs(self):
        for artifact in (
            "ReaderWriterDDS.cpp",
            "ReaderWriterDDS.cpp.obj",
            "libosgdb_dds-build.a",
            "libosgdb_dds-prefix.a",
            "ninja_deps",
            "ninja_log",
            "openmw",
        ):
            self.assertIn(artifact, BUILD)
        self.assertIn("restore_authoritative_builds", BUILD)
        self.assertIn("576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099", BUILD)

    def test_stage_and_runner_preserve_evidence_boundaries(self):
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("physical_ps3_evidence = $false", STAGE)
        self.assertIn("hardware_package_created = $false", RUN)
        self.assertIn("physical_ps3_evidence = $false", RUN)
        self.assertIn("ddsMatches.Count -eq 42", RUN)
        self.assertIn("$bytesTotal -eq 928800", RUN)
        self.assertIn("$formatCounts.DXT1 -eq 37", RUN)
        self.assertIn("$formatCounts.DXT3 -eq 5", RUN)
        self.assertIn("$entryAccounted -ne $entryTotal", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("fatal_lines -eq 0", RUN)

    def test_report_records_measured_dominant_phase_when_present(self):
        report_path = ROOT / "reports/renderer/wp1262-dds-read-phase-timing.json"
        if not report_path.exists():
            self.skipTest("WP1262 report is written after replicated RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1262-DDS-READ-PHASE-TIMING")
        self.assertEqual(report["status"], "diagnostic_complete")
        self.assertEqual(report["coverage"]["texture_misses"], 42)
        self.assertEqual(report["coverage"]["decoded_bytes"], 928800)
        self.assertEqual(report["coverage"]["formats"], {"DXT1": 37, "DXT3": 5})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
