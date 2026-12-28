import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT
    / "overlays/openmw-0.51.0/wp1281-ps3-osg-array-size-construction-profile.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-osg-array-size-construction-profile-wp1281.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT
    / "scripts/package-openmw-osg-array-size-construction-profile-nativepack-wp1281.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-osg-array-size-construction-profile-rpcs3-wp1281.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-osg-array-size-construction-profile-rpcs3-wp1281.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-current-osg-graph-phase-rpcs3-wp1278.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (
        ROOT / "reports/renderer/wp1281-osg-array-size-construction-profile.json"
    ).read_text(encoding="utf-8")
)


class Wp1281OsgArraySizeConstructionProfileTests(unittest.TestCase):
    def test_probe_records_every_type_and_size_bucket(self):
        for field in (
            "mArrayCount",
            "mArrayBytes",
            "mArrayUs",
            "mVertexArrayCount",
            "mNormalArrayCount",
            "mColorArrayCount",
            "mUvArrayCount",
            "mSmallArrayCount",
            "mMediumArrayCount",
            "mLargeArrayCount",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("bytes <= 256", PATCH)
        self.assertIn("bytes <= 2048", PATCH)
        self.assertIn("OPENMW_PS3_WP1281_OSG_ARRAY_PROFILE schema=1", PATCH)

    def test_probe_is_psl1ght_only_and_does_not_change_array_values(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("values.size()", PATCH)
        self.assertIn("values.data()", PATCH)
        self.assertNotIn("memcpy", PATCH)
        self.assertNotIn("reserve", PATCH)

    def test_fifteenth_build_layer_and_nineteenth_package_marker_are_generic(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA15_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra15_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA19_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA15_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA19_MARKER", PACKAGE)

    def test_package_and_stage_lock_exact_identity(self):
        self.assertIn(
            "54e1493d15aa9c50533b29ddd65c5698d796ee2e1d565e658d6737375c8f9559",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="2810b8"', PACKAGE)
        self.assertIn(
            "b511c86daff13062454fc88f6ab7d517e617d14cad593fcfd3d5721fda296977",
            STAGE,
        )
        self.assertIn("WP-1278-CURRENT-OSG-GRAPH-PHASE", STAGE)

    def test_inherited_wp1278_runner_accepts_exact_derived_stage(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("-ExpectedEbootSha256", RUNNER)
        self.assertIn("WP-1281-OSG-ARRAY-SIZE-CONSTRUCTION-PROFILE", RUNNER)

    def test_runner_requires_exact_population_and_redundant_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUNNER)
        for exact in ("662", "529584", "146916", "137808", "97944"):
            self.assertIn(exact, RUNNER)
        self.assertIn("smallCount", RUNNER)
        self.assertIn("vertexCount", RUNNER)
        self.assertIn("current_osg_graph_phase_geometry_us", RUNNER)

    def test_report_reconciles_size_and_type_populations(self):
        corpus = REPORT["corpus"]
        buckets = REPORT["size_buckets"]
        types = REPORT["semantic_types"]
        self.assertEqual(sum(item["arrays"] for item in buckets.values()), corpus["arrays"])
        self.assertEqual(sum(item["bytes"] for item in buckets.values()), corpus["source_bytes"])
        self.assertEqual(sum(item["us"] for item in buckets.values()), REPORT["aggregate"]["array_us"])
        self.assertEqual(sum(item["arrays"] for item in types.values()), corpus["arrays"])
        self.assertEqual(sum(item["bytes"] for item in types.values()), corpus["source_bytes"])
        self.assertEqual(sum(item["us"] for item in types.values()), REPORT["aggregate"]["array_us"])

    def test_report_selects_larger_geometry_residual(self):
        aggregate = REPORT["aggregate"]
        self.assertEqual(aggregate["array_share_of_geometry_percent"], 14.28)
        self.assertEqual(aggregate["geometry_excluding_array_us"], 45771)
        self.assertEqual(aggregate["geometry_excluding_array_percent"], 85.72)
        self.assertIn("residual", REPORT["next_measurement"]["name"])

    def test_only_successful_guest_run_is_accepted(self):
        attempts = REPORT["runtime_attempts"]
        self.assertFalse(attempts[0]["accepted"])
        self.assertFalse(attempts[0]["guest_executed"])
        self.assertIn("VK_ERROR_OUT_OF_HOST_MEMORY", attempts[0]["failure"])
        self.assertTrue(attempts[1]["accepted"])
        self.assertTrue(attempts[1]["guest_executed"])

    def test_diagnostic_is_correct_but_not_promoted_or_packaged_for_hardware(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["production_policy_changed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertEqual(REPORT["pending_hardware_checkpoint"], "WP1279 v2.29")


if __name__ == "__main__":
    unittest.main()
