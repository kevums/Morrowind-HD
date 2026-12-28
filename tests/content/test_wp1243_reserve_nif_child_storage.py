import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1243-ps3-reserve-nif-child-storage.patch").read_text(encoding="utf-8")
INACTIVE = (ROOT / "overlays/openmw-0.51.0/wp1243-ps3-reserve-nif-child-storage-inactive-v1.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-reserve-nif-child-storage-timing-wp1243.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-reserve-nif-child-storage-nativepack-wp1243.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-reserve-nif-child-storage-rpcs3-wp1243.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-reserve-nif-child-storage-rpcs3-wp1243.ps1").read_text(encoding="utf-8")
REPEATS = (ROOT / "scripts/run-reserve-nif-child-storage-repeats-rpcs3-wp1243.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1243-reserve-nif-child-storage.json").read_text(encoding="utf-8"))


class ReserveNifChildStorageTests(unittest.TestCase):
    def test_active_candidate_uses_actual_ps3_guard(self):
        self.assertIn("#ifdef __PSL1GHT__", PATCH)
        self.assertNotIn("__CELLOS_LV2__", PATCH)
        self.assertIn("reservePs3Children", PATCH)
        self.assertIn("children.size()", PATCH)
        self.assertIn("dynamic_cast<NifOsg::MatrixTransform*>", PATCH)

    def test_inactive_build_is_preserved_and_excluded(self):
        self.assertIn("#ifdef __CELLOS_LV2__", INACTIVE)
        self.assertIn("063d6f3dd913f0095c53502dfe579fb955b3c8ff8cf3ba54abb7a24e8105b0ac", BUILD)
        self.assertEqual(REPORT["excluded_builds"][0]["version"], "v1")
        self.assertIn("byte-identical", REPORT["excluded_builds"][0]["reason"])

    def test_active_identity_is_pinned_through_runtime(self):
        raw = "a6132f93589fe663fd41bac4e1d785d83480c997d2ce23c12c6076de55ce5a92"
        eboot = "0a2214ded312ddc8193982aa711cdc3e146d3052d782db4646ee01a73b75d982"
        self.assertIn(raw, PACKAGE)
        self.assertIn(eboot, STAGE)
        self.assertIn(eboot, RUN)

    def test_runner_preserves_control_and_correctness_gates(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("compact_water_grid_observed", RUN)
        self.assertIn("stereo_fixed_ui_gate_passed", RUN)
        self.assertIn("$expectedOriginalHash", REPEATS)
        self.assertIn("RPCS3_CONFIG_RESTORED", REPEATS)

    def test_report_rejects_targeted_graph_regression(self):
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertEqual(REPORT["candidate_medians_microseconds"]["graph"], 75008)
        self.assertEqual(REPORT["control_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["median_change_percent"]["graph_reduction"], -0.48)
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
