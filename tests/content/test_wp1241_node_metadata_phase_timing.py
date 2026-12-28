import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1241-ps3-node-metadata-phase-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-node-metadata-phase-timing-wp1241.sh").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-node-metadata-phase-timing-rpcs3-wp1241.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1241-node-metadata-phase-timing.json").read_text(encoding="utf-8"))


class NodeMetadataPhaseTimingTests(unittest.TestCase):
    def test_patch_splits_every_metadata_operation(self):
        for member in (
            "mNodeBillboardUs",
            "mNodeNameUs",
            "mNodeParentLinkUs",
            "mNodeRootAssignUs",
            "mNodeRecordIndexUs",
        ):
            self.assertIn(member, PATCH)

    def test_patch_preserves_the_original_operations(self):
        self.assertIn("node->setName(nifNode->mName)", PATCH)
        self.assertIn("parentNode->addChild(node)", PATCH)
        self.assertIn('node->setUserValue("recordIndex", nifNode->mRecordIndex)', PATCH)
        self.assertIn("node_metadata_us=%llu/%llu/%llu/%llu/%llu", PATCH)

    def test_build_and_runner_layer_on_node_setup_diagnostic(self):
        self.assertIn("wp1240_applied", BUILD)
        self.assertIn("node_metadata_us=", BUILD)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$accountingGate", RUN)

    def test_report_selects_record_index_as_bounded_candidate(self):
        phases = REPORT["node_metadata_microseconds"]
        self.assertEqual(phases["parent_link"], 5169)
        self.assertEqual(phases["record_index"], 4766)
        self.assertEqual(REPORT["population"]["record_indexes"], 376)
        self.assertIn("record-index representation", REPORT["finding"])
        self.assertFalse(REPORT["production_baseline_changed"])

    def test_report_keeps_hardware_boundary_explicit(self):
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
