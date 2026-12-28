import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1270-ps3-dds-header-phase-breakdown.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-dds-header-phase-breakdown-wp1270.sh"
).read_text(encoding="utf-8")
OSG_BUILD = (
    ROOT / "scripts/build-openmw-dds-read-phase-timing-wp1262.sh"
).read_text(encoding="utf-8")
PACKAGE_BASE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-dds-header-phase-breakdown-nativepack-wp1270.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-dds-header-phase-breakdown-rpcs3-wp1270.ps1"
).read_text(encoding="utf-8")
RUN = (
    ROOT / "scripts/run-dds-header-phase-breakdown-rpcs3-wp1270.ps1"
).read_text(encoding="utf-8")


class Wp1270DdsHeaderPhaseBreakdownTests(unittest.TestCase):
    def test_header_measurement_is_ps3_only_and_behavior_preserving(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("magicUs", PATCH)
        self.assertIn("surfaceUs", PATCH)
        self.assertIn("endianUs", PATCH)
        self.assertIn("imageAllocUs", PATCH)
        self.assertIn("OPENMW_PS3_WP1270_DDS_HEADER_PHASE schema=1", PATCH)
        self.assertNotIn("requestedPayloadBytes =", PATCH)
        self.assertNotIn("setUnbuffered", PATCH)

    def test_second_osg_diagnostic_layer_is_reversible_and_verified(self):
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA2_PATCH", OSG_BUILD)
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA2_MARKER", OSG_BUILD)
        self.assertIn("apply --check --recount", OSG_BUILD)
        self.assertIn("OPENMW_PS3_WP1262_OSG_EXTRA2_PATCH", BUILD)
        self.assertIn("build-openmw-fused-dds-unbuffered-interaction-wp1269.sh", BUILD)

    def test_eleventh_native_marker_is_supported(self):
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA11_MARKER", PACKAGE_BASE)
        self.assertIn("extra11_marker", PACKAGE_BASE)
        self.assertIn("OPENMW_PS3_WP1270_DDS_HEADER_PHASE schema=1", PACKAGE)

    def test_stage_and_runner_are_diagnostic_only_and_exactly_accounted(self):
        self.assertIn("WP-1269-FUSED-DDS-UNBUFFERED-INTERACTION", STAGE)
        self.assertIn("production_policy_changed = $false", STAGE)
        self.assertIn("header_phase_markers", RUN)
        self.assertIn("$headerMatches.Count -eq 42", RUN)
        self.assertIn("header_phase_accounting_passed", RUN)
        self.assertIn("$headerUs -eq $parentHeaderUs", RUN)
        for text in (STAGE, RUN):
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)

    def test_report_records_diagnostic_finding(self):
        path = ROOT / "reports/renderer/wp1270-dds-header-phase-breakdown.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1270-DDS-HEADER-PHASE-BREAKDOWN")
        self.assertEqual(report["decision"], "diagnostic_complete")
        self.assertEqual(report["header_phase_us"]["parent_header"], 5574)
        self.assertTrue(report["correctness"]["header_accounting_passed"])
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
