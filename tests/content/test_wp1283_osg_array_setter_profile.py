import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1283-ps3-osg-array-setter-profile.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-osg-array-setter-profile-wp1283.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-osg-array-setter-profile-nativepack-wp1283.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-osg-array-setter-profile-rpcs3-wp1283.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-osg-array-setter-profile-rpcs3-wp1283.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-current-nigeometry-residual-profile-rpcs3-wp1282.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1283-osg-array-setter-profile.json").read_text(
        encoding="utf-8"
    )
)


class Wp1283OsgArraySetterProfileTests(unittest.TestCase):
    def test_probe_profiles_every_semantic_setter_without_policy_change(self):
        for field in (
            "mArraySetterCount",
            "mArraySetterUs",
            "mVertexArraySetterCount",
            "mNormalArraySetterCount",
            "mColorArraySetterCount",
            "mUvArraySetterCount",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1", PATCH)
        self.assertIn("geometry->setVertexArray", PATCH)
        self.assertIn("geometry->setNormalArray", PATCH)
        self.assertIn("geometry->setColorArray", PATCH)
        self.assertIn("geometry->setTexCoordArray", PATCH)
        self.assertNotIn("reserve", PATCH)
        self.assertNotIn("memcpy", PATCH)

    def test_probe_is_psl1ght_only(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("std::chrono::steady_clock", PATCH)

    def test_seventeenth_build_and_twenty_first_package_layers_are_generic(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA17_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra17_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA21_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA17_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA21_MARKER", PACKAGE)

    def test_package_and_stage_lock_exact_identity(self):
        self.assertIn(
            "df97c29d955ff797b4ad7de1f834e0089b9d0f89240d6b56bf406cc343c70cd5",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="2810e8"', PACKAGE)
        self.assertIn(
            "3832c75eaf97614ee86314898a79f267c67e32a16374afda11d63fd502f15e96",
            STAGE,
        )
        self.assertIn("WP-1282-CURRENT-NIGEOMETRY-RESIDUAL-PROFILE", STAGE)

    def test_inherited_wp1282_runner_accepts_the_exact_derived_stage(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("-ExpectedEbootSha256", RUNNER)
        self.assertIn("WP-1283-OSG-ARRAY-SETTER-PROFILE", RUNNER)

    def test_runner_requires_exact_corpus_and_hierarchical_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUNNER)
        for exact in ("662", "184", "110", "529584"):
            self.assertIn(exact, RUNNER)
        for relation in (
            "$setterUs -ne",
            "$setterUs -gt $arrayOverhead",
            "$controlUs -ne",
        ):
            self.assertIn(relation, RUNNER)

    def test_report_reconciles_setter_and_geometry_hierarchies(self):
        aggregate = REPORT["aggregate"]
        self.assertEqual(
            aggregate["setter_us"] + aggregate["control_us"],
            aggregate["array_overhead_us"],
        )
        semantic_total = sum(item["us"] for item in REPORT["semantic_setters"].values())
        self.assertEqual(semantic_total, aggregate["setter_us"])
        hierarchy = REPORT["current_geometry_hierarchy"]
        measured = sum(
            hierarchy[name]
            for name in (
                "object_us",
                "primitive_us",
                "array_constructor_us",
                "array_overhead_us",
                "drawable_us",
                "data_residual_us",
                "post_us",
                "attach_us",
                "outer_residual_us",
            )
        )
        self.assertEqual(measured, hierarchy["fully_reconciled_us"])

    def test_report_ranks_uv_by_total_but_color_by_per_call(self):
        semantic = REPORT["semantic_setters"]
        self.assertGreater(semantic["uv"]["us"], semantic["normal"]["us"])
        self.assertGreater(semantic["color"]["average_us"], semantic["uv"]["average_us"])
        self.assertEqual(REPORT["aggregate"]["setter_share_of_array_overhead_percent"], 90.21)

    def test_dependency_inspection_selects_internal_subphase_measurement(self):
        inspection = REPORT["dependency_inspection"]
        self.assertEqual(
            inspection["openscenegraph_revision"],
            "a827840baf0786d72e11ac16d5338a4ee25779db",
        )
        observed = "\n".join(inspection["observed_setter_work"])
        for operation in ("dirtyGLObjects", "dirtyBound", "dispatcher", "vertex buffer"):
            self.assertIn(operation, observed)
        self.assertIn("internal-subphase", REPORT["next_measurement"]["name"])

    def test_diagnostic_is_correct_restored_and_not_promoted(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["production_policy_changed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertEqual(
            REPORT["production_build_restored_sha256"],
            "576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099",
        )
        self.assertEqual(REPORT["pending_hardware_checkpoint"], "WP1285 v2.31")


if __name__ == "__main__":
    unittest.main()
