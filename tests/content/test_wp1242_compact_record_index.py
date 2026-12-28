import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1242-ps3-compact-record-index.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-compact-record-index-timing-wp1242.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-compact-record-index-nativepack-wp1242.sh").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-compact-record-index-rpcs3-wp1242.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1242-compact-record-index.json").read_text(encoding="utf-8"))


class CompactRecordIndexTests(unittest.TestCase):
    def test_candidate_used_the_wrong_ps3_guard(self):
        self.assertIn("#ifdef __CELLOS_LV2__", PATCH)
        self.assertIn("mPs3RecordIndex(copy.mPs3RecordIndex)", PATCH)
        self.assertIn("setPs3RecordIndex", PATCH)
        self.assertIn("getPs3RecordIndex", PATCH)
        self.assertFalse(REPORT["candidate_behavior"]["intended_candidate_body_activated"])
        self.assertFalse(REPORT["candidate_behavior"]["diagnostic_valid_for_intended_candidate"])
        self.assertEqual(REPORT["candidate_behavior"]["actual_ps3_build_guard"], "__PSL1GHT__")

    def test_candidate_retains_generic_root_and_non_ps3_paths(self):
        self.assertIn('node->setUserValue("recordIndex", nifNode->mRecordIndex)', PATCH)
        self.assertIn("#ifndef __CELLOS_LV2__", PATCH)
        self.assertIn("searchNode.getUserValue", PATCH)

    def test_diagnostic_is_control_matched_and_identity_pinned(self):
        self.assertIn("wp1228_applied", BUILD)
        self.assertIn("wp1231_timing_applied", BUILD)
        self.assertIn("f461d6bd92433312becd22feb8be8aeac55274a8b6ee59a7e617e6813ea2b6fe", PACKAGE)
        self.assertIn("f1685e8a013a8ba29551fa69e13bf1e4ab634c031e8a727962ed1c377ff976a0", RUN)

    def test_report_rejects_invalid_candidate_without_causal_claim(self):
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertEqual(REPORT["candidate_medians_microseconds"]["graph"], 77329)
        self.assertEqual(REPORT["control_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["median_change_percent"]["graph_reduction"], -3.59)
        self.assertIn("does not measure the intended direct-field candidate", REPORT["measurement_boundary"])
        self.assertFalse(REPORT["candidate_overlay_applied_to_active_source"])
        self.assertEqual(REPORT["active_production_baseline"], "WP-1239-SEMANTIC-TEXTURE-TYPE-CACHE")

    def test_invalid_build_still_preserved_inherited_correctness(self):
        self.assertEqual(REPORT["correctness"]["runs_passed"], 3)
        self.assertEqual(REPORT["correctness"]["fatal_lines_total"], 0)
        self.assertTrue(REPORT["correctness"]["memory_floor_passed"])
        self.assertFalse(REPORT["hardware_package_created"])

    def test_report_keeps_cursor_gate_correct(self):
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
