import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1240-ps3-node-setup-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-node-setup-phase-timing-wp1240.sh").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-node-setup-phase-timing-rpcs3-wp1240.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1240-node-setup-phase-timing.json").read_text(encoding="utf-8"))


class NodeSetupPhaseTimingTests(unittest.TestCase):
    def test_patch_times_each_bounded_node_setup_phase(self):
        for member in (
            "mNodeCreateUs",
            "mNodeMetadataUs",
            "mNodeExtraScanUs",
            "mNodePolicyUs",
            "mNodeUpdaterAllocUs",
            "mNodeSpecialUs",
            "mNodeChildDispatchUs",
            "mRootDispatchUs",
            "mNodeTailUs",
        ):
            self.assertIn(member, PATCH)

    def test_patch_counts_coverage_and_emits_one_record_per_model(self):
        self.assertIn("node_setup_us=%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu/%llu", PATCH)
        self.assertIn("node_setup_counts=%u/%u/%u/%u/%u/%u", PATCH)
        self.assertIn("mPlainGroupCount", PATCH)
        self.assertIn("mMatrixTransformCount", PATCH)

    def test_build_and_runner_require_inherited_control_layers(self):
        self.assertIn("wp1228_applied", BUILD)
        self.assertIn("prebufferSmallPs3Nif", BUILD)
        self.assertIn("wp1232_applied", BUILD)
        self.assertIn("node_setup_us=", BUILD)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$accountingGate", RUN)

    def test_report_identifies_metadata_without_changing_production(self):
        self.assertEqual(REPORT["decision"], "diagnostic_complete")
        self.assertEqual(REPORT["node_setup_microseconds"]["total"], 19086)
        self.assertEqual(REPORT["node_setup_microseconds"]["metadata"], 10836)
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["production_baseline_changed"])

    def test_report_keeps_hardware_boundary_explicit(self):
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
