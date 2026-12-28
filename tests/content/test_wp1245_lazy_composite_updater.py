import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
CANDIDATE = (ROOT / "overlays/openmw-0.51.0/wp1245-ps3-lazy-composite-updater.patch").read_text(encoding="utf-8")
TIMING = (ROOT / "overlays/openmw-0.51.0/wp1245-ps3-lazy-composite-updater-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-lazy-composite-updater-timing-wp1245.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-lazy-composite-updater-nativepack-wp1245.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-lazy-composite-updater-rpcs3-wp1245.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-lazy-composite-updater-rpcs3-wp1245.ps1").read_text(encoding="utf-8")
REPEATS = (ROOT / "scripts/run-lazy-composite-updater-repeats-rpcs3-wp1245.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1245-lazy-composite-updater.json").read_text(encoding="utf-8"))


class LazyCompositeUpdaterTests(unittest.TestCase):
    def test_candidate_is_ps3_lazy_and_non_ps3_eager(self):
        self.assertIn("#if !defined(__PSL1GHT__)", CANDIDATE)
        self.assertIn("composite = new SceneUtil::CompositeStateSetUpdater", CANDIDATE)
        self.assertIn("if (!composite)", CANDIDATE)
        self.assertIn("if (composite && composite->getNumControllers() > 0)", CANDIDATE)

    def test_all_controller_additions_use_one_lazy_helper(self):
        self.assertEqual(CANDIDATE.count("+                    addCompositeController(composite,"), 4)
        self.assertEqual(CANDIDATE.count("+            composite->addController(controller);"), 1)
        self.assertEqual(CANDIDATE.count("-                    composite->addController("), 4)

    def test_diagnostic_counts_opportunities_allocations_and_controllers(self):
        self.assertIn("mCompositeUpdaterOpportunities", TIMING)
        self.assertIn("mCompositeUpdaterAllocations", TIMING)
        self.assertIn("mCompositeControllers", TIMING)
        self.assertIn("lazy_composite=%u/%u/%u", TIMING)

    def test_build_uses_exact_source_snapshot_restoration(self):
        for filename in (
            "niffile.cpp", "niffile.hpp", "imagemanager.cpp", "imagemanager.hpp",
            "nifloader.cpp", "nifloader.hpp", "scenemanager.cpp",
        ):
            self.assertGreaterEqual(BUILD.count(f'"${{backup_root}}/{filename}"'), 2)
        self.assertNotIn("git -C \"${source_root}\" apply --recount -R", BUILD)

    def test_identity_is_pinned_through_runtime(self):
        raw = "60693b34d5a897c9fed72038c5f867653455fd80ad3f957051b200d946621c08"
        eboot = "ee3eb85a7ec9de995645ff205859d7a92795302391fce5d335bf419cda173e4e"
        self.assertIn(raw, PACKAGE)
        self.assertIn("280d10", PACKAGE)
        self.assertIn(eboot, STAGE)
        self.assertIn(eboot, RUN)

    def test_runner_requires_full_avoidance_and_correctness(self):
        self.assertIn("$opportunities -eq 376", RUN)
        self.assertIn("$allocations -eq 0", RUN)
        self.assertIn("$controllers -eq 0", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("compact_water_grid_observed", RUN)
        self.assertIn("stereo_fixed_ui_gate_passed", RUN)
        self.assertIn("$expectedOriginalHash", REPEATS)
        self.assertIn("RPCS3_CONFIG_RESTORED", REPEATS)

    def test_report_rejects_targeted_graph_regression(self):
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertEqual(REPORT["candidate_medians_microseconds"]["graph"], 76266)
        self.assertEqual(REPORT["control_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["median_change_percent"]["graph_reduction"], -2.16)
        self.assertEqual(REPORT["allocation_result"]["allocations_avoided_per_run"], 376)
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
