import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1244-ps3-composite-updater-utilization.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-composite-updater-utilization-wp1244.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-composite-updater-utilization-nativepack-wp1244.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-composite-updater-utilization-rpcs3-wp1244.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-composite-updater-utilization-rpcs3-wp1244.ps1").read_text(encoding="utf-8")
NULL_AUDIO = (ROOT / "scripts/run-composite-updater-utilization-null-audio-rpcs3-wp1244.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1244-composite-updater-utilization.json").read_text(encoding="utf-8"))


class CompositeUpdaterUtilizationTests(unittest.TestCase):
    def test_probe_counts_allocations_users_and_controllers(self):
        self.assertIn("mCompositeUpdaterAllocations", PATCH)
        self.assertIn("mCompositeUpdaterUsers", PATCH)
        self.assertIn("mCompositeControllers", PATCH)
        self.assertIn("composite_updaters=%u/%u/%u", PATCH)
        self.assertIn("composite->getNumControllers()", PATCH)

    def test_build_retains_accepted_baseline_and_diagnostic_chain(self):
        self.assertIn("OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE", BUILD)
        self.assertIn("prebufferSmallPs3Nif", BUILD)
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("apply-openmw-small-nif-prebuffer-timing-wp1231.sh", BUILD)
        self.assertIn("apply-openmw-composite-updater-utilization-wp1244.sh", BUILD)

    def test_build_restores_exact_source_snapshots(self):
        for filename in (
            "niffile.cpp", "niffile.hpp", "imagemanager.cpp", "imagemanager.hpp",
            "nifloader.cpp", "nifloader.hpp", "scenemanager.cpp",
        ):
            self.assertGreaterEqual(BUILD.count(f'"${{backup_root}}/{filename}"'), 2)
        self.assertNotIn("git -C \"${source_root}\" apply --recount -R", BUILD)
        self.assertNotIn("git -C \"${source_root}\" apply --recount --unidiff-zero -R", BUILD)

    def test_identity_is_pinned_through_runtime(self):
        raw = "db4872f24c43bd4df8ab3df88e67c418505b824c60b142d0900849fff4545983"
        eboot = "fde5b110d150d5db4056439bbf87470ee07e484b37d5020425df8b78d4954e5a"
        self.assertIn(raw, PACKAGE)
        self.assertIn(eboot, STAGE)
        self.assertIn(eboot, RUN)

    def test_runner_requires_fixed_corpus_and_correctness(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("compact_water_grid_observed", RUN)
        self.assertIn("stereo_fixed_ui_gate_passed", RUN)
        self.assertIn("$expectedOriginalHash", NULL_AUDIO)
        self.assertIn("RPCS3_CONFIG_RESTORED", NULL_AUDIO)

    def test_report_establishes_zero_utilization_without_promotion(self):
        self.assertEqual(REPORT["decision"], "measured")
        self.assertEqual(REPORT["measurement"]["composite_updater_allocations"], 376)
        self.assertEqual(REPORT["measurement"]["composite_updater_users"], 0)
        self.assertEqual(REPORT["measurement"]["composite_controllers"], 0)
        self.assertEqual(REPORT["measurement"]["longboat_allocations"], 89)
        self.assertEqual(REPORT["measurement"]["utilization_percent"], 0.0)
        self.assertFalse(REPORT["diagnostic_overlay_applied_to_active_source"])
        self.assertEqual(REPORT["active_production_baseline"], "WP-1239-SEMANTIC-TEXTURE-TYPE-CACHE")

    def test_report_preserves_recovery_and_hardware_boundary(self):
        recovery = REPORT["source_recovery"]
        self.assertTrue(recovery["recovery_verified"])
        self.assertEqual(recovery["original_diagnostic_object_sha256"], recovery["reconstructed_diagnostic_object_sha256"])
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
