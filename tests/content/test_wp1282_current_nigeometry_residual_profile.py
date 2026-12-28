import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT
    / "overlays/openmw-0.51.0/wp1282-ps3-current-nigeometry-residual-profile.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-current-nigeometry-residual-profile-wp1282.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT
    / "scripts/package-openmw-current-nigeometry-residual-profile-nativepack-wp1282.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-current-nigeometry-residual-profile-rpcs3-wp1282.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-current-nigeometry-residual-profile-rpcs3-wp1282.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-osg-array-size-construction-profile-rpcs3-wp1281.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (
        ROOT / "reports/renderer/wp1282-current-nigeometry-residual-profile.json"
    ).read_text(encoding="utf-8")
)


class Wp1282CurrentNiGeometryResidualProfileTests(unittest.TestCase):
    def test_probe_covers_the_current_geometry_hierarchy(self):
        for field in (
            "mGeometryObjectUs",
            "mGeometryDataUs",
            "mGeometryPrimitiveUs",
            "mGeometryArraySectionUs",
            "mGeometryDrawableUs",
            "mGeometryPostUs",
            "mGeometryAttachUs",
            "mPrimitiveSetCount",
            "mSkinGeometryCount",
            "mMorphGeometryCount",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("OPENMW_PS3_WP1282_NIGEOMETRY_RESIDUAL_PROFILE schema=1", PATCH)

    def test_probe_is_psl1ght_only_and_preserves_render_calls(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("applyDrawableProperties", PATCH)
        self.assertIn("parentNode->addChild(drawable)", PATCH)
        self.assertNotIn("reserve", PATCH)
        self.assertNotIn("memcpy", PATCH)

    def test_sixteenth_build_layer_and_twentieth_package_marker_are_generic(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA16_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra16_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA20_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA16_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA20_MARKER", PACKAGE)

    def test_package_and_stage_lock_exact_identity(self):
        self.assertIn(
            "4e9737fad8a1f58376c062da8d16f55cb8509299484389305eea33a120d00f30",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="2810d0"', PACKAGE)
        self.assertIn(
            "e06cd131550309912934b6f0aa59b95e2f7f5f76f21f3f9f05db154471a8b8b7",
            STAGE,
        )
        self.assertIn("WP-1281-OSG-ARRAY-SIZE-CONSTRUCTION-PROFILE", STAGE)

    def test_inherited_wp1281_runner_accepts_the_exact_derived_stage(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("-ExpectedEbootSha256", RUNNER)
        self.assertIn("WP-1282-CURRENT-NIGEOMETRY-RESIDUAL-PROFILE", RUNNER)

    def test_runner_requires_exact_population_and_hierarchical_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUNNER)
        for exact in ("184", "662", "529584"):
            self.assertIn(exact, RUNNER)
        for relation in (
            "$arrayConstructor -gt $arraySection",
            "$dataAccounted -ne ($primitive + $arraySection + $drawable)",
            "$outerAccounted -ne ($object + $data + $post + $attach)",
        ):
            self.assertIn(relation, RUNNER)

    def test_report_fully_reconciles_the_geometry_interval(self):
        aggregate = REPORT["aggregate"]
        measured = sum(
            aggregate[name]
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
        self.assertEqual(measured, aggregate["geometry_us"])
        self.assertEqual(aggregate["fully_reconciled_us"], aggregate["geometry_us"])

    def test_report_selects_array_overhead_as_the_next_measurement(self):
        aggregate = REPORT["aggregate"]
        self.assertEqual(aggregate["array_overhead_us"], 23445)
        self.assertEqual(REPORT["geometry_phase_shares_percent"]["array_overhead"], 37.39)
        self.assertEqual(REPORT["array_section"]["overhead_share_percent"], 73.39)
        self.assertIn("setter", REPORT["next_measurement"]["name"].lower())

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
