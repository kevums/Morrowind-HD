import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1271-ps3-fused-dds-header-read.patch"
).read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-fused-dds-header-read-wp1271.sh").read_text(
    encoding="utf-8"
)
OSG_BUILD = (
    ROOT / "scripts/build-openmw-dds-read-phase-timing-wp1262.sh"
).read_text(encoding="utf-8")
PACKAGE_BASE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PRODUCTION_PATCH = (
    ROOT
    / "overlays/openscenegraph-3.6.5/wp1271-ps3-fused-dds-header-read-production.patch"
).read_text(encoding="utf-8")
PRODUCTION_BUILD = (
    ROOT / "scripts/build-openmw-fused-dds-header-read-production-wp1271.sh"
).read_text(encoding="utf-8")
PRODUCTION_PACKAGE = (
    ROOT
    / "scripts/package-openmw-fused-dds-header-read-production-nativepack-wp1271.sh"
).read_text(encoding="utf-8")
PRODUCTION_STAGE = (
    ROOT / "scripts/stage-fused-dds-header-read-production-rpcs3-wp1271.ps1"
).read_text(encoding="utf-8")
PRODUCTION_RUN = (
    ROOT / "scripts/run-fused-dds-header-read-production-rpcs3-wp1271.ps1"
).read_text(encoding="utf-8")


class Wp1271FusedDdsHeaderReadTests(unittest.TestCase):
    def test_ps3_reads_exact_magic_and_surface_header_once(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("unsigned char ps3HeaderBytes[4 + sizeof(ddsd)]", PATCH)
        self.assertIn(
            "_istream.read(reinterpret_cast<char*>(ps3HeaderBytes), sizeof(ps3HeaderBytes))",
            PATCH,
        )
        self.assertIn("memcpy(&ddsd, ps3HeaderBytes + 4, sizeof(ddsd))", PATCH)
        self.assertIn("ps3HeaderReturned != static_cast<std::streamsize>", PATCH)
        self.assertIn("OPENMW_PS3_WP1271_FUSED_DDS_HEADER schema=1", PATCH)

    def test_non_ps3_two_read_path_is_retained(self):
        self.assertIn("char filecode[4]", PATCH)
        self.assertIn("_istream.read(filecode, 4)", PATCH)
        self.assertIn("_istream.read((char*)(&ddsd), sizeof(ddsd))", PATCH)
        self.assertIn("#else", PATCH)

    def test_third_osg_layer_and_twelfth_native_marker_are_supported(self):
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA3_PATCH", OSG_BUILD)
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA3_MARKER", OSG_BUILD)
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA3_PATCH", BUILD)
        self.assertIn("build-openmw-dds-header-phase-breakdown-wp1270.sh", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA12_MARKER", PACKAGE_BASE)
        self.assertIn("extra12_marker", PACKAGE_BASE)

    def test_runner_contract_when_present(self):
        path = ROOT / "scripts/run-fused-dds-header-read-rpcs3-wp1271.ps1"
        if not path.exists():
            self.skipTest("WP1271 runner is written after native image identity is known")
        run = path.read_text(encoding="utf-8")
        self.assertIn("$fusedHeaderMatches.Count -eq 42", run)
        self.assertIn("fused_header_requested_bytes", run)
        self.assertIn("fused_header_returned_bytes", run)
        self.assertIn("same_177_stream_identity_passed", run)
        self.assertIn("hardware_package_created = $false", run)
        self.assertIn("physical_ps3_evidence = $false", run)

    def test_report_records_decision_when_present(self):
        path = ROOT / "reports/renderer/wp1271-fused-dds-header-read.json"
        if not path.exists():
            self.skipTest("WP1271 report is written after replicated RPCS3 evidence")
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1271-FUSED-DDS-HEADER-READ")
        self.assertIn(report["decision"], {"accepted", "rejected"})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])

    def test_stripped_production_candidate_retains_only_the_ps3_policy(self):
        self.assertIn("#if defined(__PSL1GHT__)", PRODUCTION_PATCH)
        self.assertIn("unsigned char ps3HeaderBytes[4 + sizeof(ddsd)]", PRODUCTION_PATCH)
        self.assertNotIn("OPENMW_PS3_WP1271_FUSED_DDS_HEADER", PRODUCTION_PATCH)
        self.assertIn("wp1271-ps3-fused-dds-header-read-production.patch", PRODUCTION_BUILD)
        self.assertIn("099fc6b3d2bc796b3399f5f778f9ac1", PRODUCTION_PACKAGE)
        self.assertIn("diagnostics_stripped = $true", PRODUCTION_STAGE)
        self.assertIn("fused_dds_header_read = $true", PRODUCTION_STAGE)
        self.assertIn("WP-1271-FUSED-DDS-HEADER-READ-PRODUCTION", PRODUCTION_RUN)

    def test_accepted_report_records_performance_and_production_gates(self):
        report = json.loads(
            (ROOT / "reports/renderer/wp1271-fused-dds-header-read.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["decision"], "accepted")
        self.assertTrue(report["passed_correctness"])
        self.assertTrue(report["passed_performance"])
        self.assertEqual(report["median_comparison"]["header_us"]["candidate"], 3742)
        self.assertEqual(report["production_candidate"]["diagnostic_markers_observed"], 0)
        self.assertEqual(report["production_candidate"]["software_cursor_markers"]["draw"], 1)
        self.assertFalse(report["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
