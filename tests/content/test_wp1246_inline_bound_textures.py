import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
CANDIDATE = (ROOT / "overlays/openmw-0.51.0/wp1246-ps3-inline-bound-textures.patch").read_text(encoding="utf-8")
TIMING = (ROOT / "overlays/openmw-0.51.0/wp1246-ps3-inline-bound-textures-timing.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-inline-bound-textures-timing-wp1246.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-inline-bound-textures-nativepack-wp1246.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-inline-bound-textures-rpcs3-wp1246.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-inline-bound-textures-rpcs3-wp1246.ps1").read_text(encoding="utf-8")
REPEATS = (ROOT / "scripts/run-inline-bound-textures-repeats-rpcs3-wp1246.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1246-inline-bound-textures.json").read_text(encoding="utf-8"))


class InlineBoundTextureTests(unittest.TestCase):
    def test_candidate_is_ps3_only_with_heap_fallback(self):
        self.assertIn("#if defined(__PSL1GHT__)", CANDIDATE)
        self.assertIn("boost::container::small_vector<unsigned int, 4>", CANDIDATE)
        self.assertIn("using BoundTextureList = std::vector<unsigned int>;", CANDIDATE)
        self.assertEqual(CANDIDATE.count("boost/container/small_vector.hpp"), 1)

    def test_candidate_routes_only_bound_texture_lists(self):
        self.assertIn("BoundTextureList mBoundTextures", CANDIDATE)
        self.assertIn("BoundTextureList& boundTextures", CANDIDATE)
        self.assertNotIn("mipmapOffsets", CANDIDATE)

    def test_diagnostic_profiles_entry_post_property_and_spills(self):
        for marker in (
            "mBoundTextureEntryElements", "mBoundTexturePostPropertyElements",
            "mBoundTextureZeroEntryNodes", "mBoundTextureOneEntryNodes",
            "mBoundTextureTwoToFourEntryNodes", "mBoundTextureEntrySpillNodes",
            "mBoundTexturePostPropertySpillNodes", "mBoundTextureMaxElements",
            "bound_texture_profile=%u/%u/%u/%u/%u/%u/%u/%u",
        ):
            self.assertIn(marker, TIMING)

    def test_build_uses_exact_source_snapshot_restoration(self):
        for filename in (
            "niffile.cpp", "niffile.hpp", "imagemanager.cpp", "imagemanager.hpp",
            "nifloader.cpp", "nifloader.hpp", "scenemanager.cpp",
        ):
            self.assertGreaterEqual(BUILD.count(f'"${{backup_root}}/{filename}"'), 2)
        self.assertNotIn("git -C \"${source_root}\" apply --recount -R", BUILD)

    def test_identity_is_pinned_through_runtime(self):
        raw = "a637fda317f9a89ae8304553ff847fe7d55df8a426ebb8a375affe0526d90512"
        eboot = "547eefc99d65ae56c664b71dfa88ac4c1cc4458780b1db0ff89de1f531d72f4e"
        self.assertIn(raw, PACKAGE)
        self.assertIn("280d70", PACKAGE)
        self.assertIn(eboot, STAGE)
        self.assertIn(eboot, RUN)

    def test_runner_requires_full_profile_and_correctness(self):
        self.assertIn("$profiledNodes -eq 376", RUN)
        self.assertIn("$longboatNodes -eq 89", RUN)
        self.assertIn("total_object_instances_accepted -eq 108", RUN)
        self.assertIn("compact_water_grid_observed", RUN)
        self.assertIn("stereo_fixed_ui_gate_passed", RUN)
        self.assertIn("$expectedOriginalHash", REPEATS)
        self.assertIn("RPCS3_CONFIG_RESTORED", REPEATS)

    def test_report_rejects_absent_opportunity_and_graph_regression(self):
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertEqual(REPORT["bound_texture_profile"]["profiled_nodes"], 376)
        self.assertEqual(REPORT["bound_texture_profile"]["entry_elements"], 0)
        self.assertEqual(REPORT["bound_texture_profile"]["maximum_elements"], 1)
        self.assertEqual(REPORT["candidate_observation"]["graph_microseconds"], 81730)
        self.assertEqual(REPORT["control_medians_microseconds"]["graph"], 74652)
        self.assertEqual(REPORT["observed_change_percent"]["graph_reduction"], -9.48)
        self.assertFalse(REPORT["candidate_overlay_applied_to_active_source"])
        self.assertEqual(REPORT["active_production_baseline"], "WP-1239-SEMANTIC-TEXTURE-TYPE-CACHE")

    def test_report_preserves_correctness_and_hardware_boundary(self):
        self.assertEqual(REPORT["correctness"]["runs_passed"], 1)
        self.assertEqual(REPORT["correctness"]["fatal_lines_total"], 0)
        self.assertTrue(REPORT["correctness"]["memory_floor_passed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("WP1216 is the first software-cursor package", REPORT["pending_hardware_gate"])
        self.assertIn("WP1214 has no software mouse", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
