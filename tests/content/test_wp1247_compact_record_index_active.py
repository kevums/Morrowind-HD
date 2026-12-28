import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
CANDIDATE = (ROOT / "overlays/openmw-0.51.0/wp1247-ps3-compact-record-index-active.patch").read_text(encoding="utf-8")
TIMING = (ROOT / "overlays/openmw-0.51.0/wp1247-ps3-compact-record-index-active-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-compact-record-index-active-timing-wp1247.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-compact-record-index-active-nativepack-wp1247.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-compact-record-index-active-rpcs3-wp1247.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-compact-record-index-active-rpcs3-wp1247.ps1").read_text(encoding="utf-8")
REPEATS = (ROOT / "scripts/run-compact-record-index-active-repeats-rpcs3-wp1247.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1247-compact-record-index-active.json").read_text(encoding="utf-8"))


class ActiveCompactRecordIndexTests(unittest.TestCase):
    def test_candidate_uses_actual_ps3_guard(self):
        self.assertIn("#if defined(__PSL1GHT__)", CANDIDATE)
        self.assertNotIn("__CELLOS_LV2__", CANDIDATE)
        self.assertIn("mPs3RecordIndex(copy.mPs3RecordIndex)", CANDIDATE)
        self.assertIn("setPs3RecordIndex", CANDIDATE)
        self.assertIn("getPs3RecordIndex", CANDIDATE)

    def test_candidate_retains_generic_root_and_non_ps3_paths(self):
        self.assertIn('node->setUserValue("recordIndex", nifNode->mRecordIndex)', CANDIDATE)
        self.assertIn("#if !defined(__PSL1GHT__)", CANDIDATE)
        self.assertIn("searchNode.getUserValue", CANDIDATE)
        self.assertIn("dynamic_cast<NifOsg::MatrixTransform*>", CANDIDATE)

    def test_diagnostic_proves_active_store_route(self):
        for marker in (
            "mRecordIndexDirectStores", "mRecordIndexGenericStores",
            "mRecordIndexStoreMismatches", "record_index_route=%u/%u/%u",
            "getPs3RecordIndex(storedIndex)",
        ):
            self.assertIn(marker, TIMING)

    def test_build_uses_exact_restoration_and_forces_future_rebuild(self):
        for filename in (
            "niffile.cpp", "niffile.hpp", "imagemanager.cpp", "imagemanager.hpp",
            "nifloader.cpp", "nifloader.hpp", "matrixtransform.cpp", "matrixtransform.hpp",
            "particle.cpp", "scenemanager.cpp",
        ):
            self.assertGreaterEqual(BUILD.count(f'"${{backup_root}}/{filename}"'), 2)
        self.assertIn("touch ", BUILD)
        self.assertIn('"${source_root}/components/nifosg/nifloader.cpp"', BUILD)
        self.assertNotIn("git -C \"${source_root}\" apply --recount -R", BUILD)

    def test_identity_is_pinned_through_runtime(self):
        raw = "36d5c653d6ad979233277dc3a8cc7bbe45319a62a5fb38ab6df4e34b85e710d0"
        eboot = "cc4836f50294cdd269904f6c02624de8f5b6211c01e6d0b1fd8666ae5855ddff"
        self.assertIn(raw, PACKAGE)
        self.assertIn("280cf8", PACKAGE)
        self.assertIn(eboot, STAGE)
        self.assertIn(eboot, RUN)

    def test_runner_requires_exact_active_route_and_correctness(self):
        self.assertIn("$direct -eq 334", RUN)
        self.assertIn("$generic -eq 42", RUN)
        self.assertIn("$mismatch -eq 0", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("stereo_fixed_ui_gate_passed", RUN)
        self.assertIn("$StartRun", REPEATS)
        self.assertIn("RPCS3_CONFIG_RESTORED", REPEATS)

    def test_report_rejects_valid_but_slower_candidate(self):
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertTrue(REPORT["active_route_result"]["intended_candidate_body_activated"])
        self.assertTrue(REPORT["active_route_result"]["diagnostic_valid_for_intended_candidate"])
        self.assertEqual(REPORT["active_route_result"]["direct_stores_verified_per_run"], 334)
        self.assertEqual(REPORT["active_route_result"]["store_mismatches_per_run"], 0)
        self.assertEqual(REPORT["candidate_medians_microseconds"]["graph"], 78164)
        self.assertEqual(REPORT["control_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["median_change_percent"]["graph_reduction"], -4.70)
        self.assertFalse(REPORT["candidate_overlay_applied_to_active_source"])
        self.assertEqual(REPORT["active_production_baseline"], "WP-1239-SEMANTIC-TEXTURE-TYPE-CACHE")

    def test_report_preserves_correctness_and_hardware_boundary(self):
        self.assertEqual(REPORT["correctness"]["runs_passed"], 3)
        self.assertEqual(REPORT["correctness"]["fatal_lines_total"], 0)
        self.assertTrue(REPORT["correctness"]["memory_floor_passed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
