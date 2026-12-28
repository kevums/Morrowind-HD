import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
OSG_PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1289-ps3-geometry-setter-subphase-profile.patch"
).read_text(encoding="utf-8")
OPENMW_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1289-ps3-osg-setter-subphase-profile.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-osg-setter-subphase-profile-wp1289.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-osg-setter-subphase-profile-nativepack-wp1289.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-osg-setter-subphase-profile-rpcs3-wp1289.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-osg-setter-subphase-profile-rpcs3-wp1289.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-osg-setter-clock-control-rpcs3-wp1288.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1289-osg-setter-subphase-profile.json").read_text(
        encoding="utf-8"
    )
)


class Wp1289OsgSetterSubphaseProfileTests(unittest.TestCase):
    def test_osg_profile_is_ps3_only_and_inactive_for_other_callers(self):
        self.assertIn("#if defined(__PSL1GHT__)", OSG_PATCH)
        self.assertIn("mActive", OSG_PATCH)
        self.assertIn("mEnabled(sPs3Wp1289SetterProfile.mActive)", OSG_PATCH)
        self.assertIn("openmw_ps3_wp1289_osg_setter_profile_begin", OSG_PATCH)
        self.assertIn("openmw_ps3_wp1289_osg_setter_profile_end", OSG_PATCH)

    def test_osg_profile_covers_all_six_requested_phases(self):
        for phase in (
            "PS3_WP1289_BINDING_REFERENCE",
            "PS3_WP1289_TEXCOORD_GROWTH",
            "PS3_WP1289_DIRTY_GL",
            "PS3_WP1289_DIRTY_BOUND",
            "PS3_WP1289_DISPATCHER",
            "PS3_WP1289_VBO",
        ):
            self.assertIn(phase, OSG_PATCH)
        for setter in (
            "setVertexArray",
            "setNormalArray",
            "setColorArray",
            "setTexCoordArray",
        ):
            self.assertIn(setter, OSG_PATCH)

    def test_openmw_brackets_only_existing_profiled_setters(self):
        self.assertEqual(
            OPENMW_PATCH.count("beginPs3OsgSetterInternalProfile(mPs3Timing)"), 4
        )
        self.assertEqual(
            OPENMW_PATCH.count("recordPs3OsgSetterInternalProfile(mPs3Timing)"), 4
        )
        self.assertIn("OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE schema=1", OPENMW_PATCH)
        for forbidden in ("reserve(", "memcpy(", "release()", "setDataVariance"):
            self.assertNotIn(forbidden, OPENMW_PATCH)

    def test_generic_build_and_package_gain_bounded_extension_slots(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA19_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra19_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA23_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA19_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA23_MARKER", PACKAGE)

    def test_build_restores_all_authoritative_osg_and_openmw_outputs(self):
        for name in (
            "Geometry.cpp",
            "Geometry.cpp.obj",
            "libosg-build.a",
            "libosg-prefix.a",
            "ninja_deps",
            "ninja_log",
            "openmw",
        ):
            self.assertIn(name, BUILD)
        self.assertIn("trap restore_authoritative_builds EXIT", BUILD)
        self.assertIn(
            "576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099",
            BUILD,
        )

    def test_package_and_stage_lock_exact_identity(self):
        self.assertIn(
            "fc1abc799f425b5c71c93494d3583080bcff426e52e6a61dedfe9c69e0279cb7",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="281178"', PACKAGE)
        self.assertIn(
            "2bad2d702f828f748ff66d6d522c6855c04a11201a6b33a4b30edaa523147b62",
            STAGE,
        )
        self.assertIn("WP-1288-OSG-SETTER-CLOCK-CONTROL", STAGE)

    def test_base_runner_accepts_exact_derived_identity(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("-ExpectedEbootSha256", RUNNER)
        self.assertIn("WP-1289-OSG-SETTER-SUBPHASE-PROFILE", RUNNER)

    def test_runner_requires_exact_corpus_and_accounting(self):
        for corpus_gate in (
            "$matches.Count -eq 42",
            "$totals.setters -eq 662",
            "$totals.internalPhases -eq 3016",
            "$totals.bindingCount -eq 662",
            "$totals.growthCount -eq 184",
            "$totals.dirtyBoundCount -eq 184",
            "$totals.vboCount -eq 662",
        ):
            self.assertIn(corpus_gate, RUNNER)
        for relation in (
            "$internalPhases -ne $phaseCountSum",
            "$internalProbes -ne $internalPhases",
            "$instrumentationUs -ne (4 * $internalProbeUs)",
            "$totals.unattributedUs - $negativeResidualUs",
        ):
            self.assertIn(relation, RUNNER)

    def test_report_reconciles_and_identifies_vbo_dominance(self):
        aggregate = REPORT["aggregate"]
        self.assertEqual(
            aggregate["setter_us"] - aggregate["outer_probe_us"],
            aggregate["outer_clock_adjusted_us"],
        )
        self.assertEqual(
            aggregate["outer_clock_adjusted_us"]
            - aggregate["estimated_internal_instrumentation_us"],
            aggregate["semantic_setter_us"],
        )
        self.assertEqual(
            aggregate["internal_phase_raw_us"] - aggregate["internal_probe_us"],
            aggregate["aggregate_adjusted_phase_us"],
        )
        self.assertEqual(
            aggregate["semantic_setter_us"] - aggregate["aggregate_adjusted_phase_us"],
            aggregate["signed_unattributed_us"],
        )
        phases = {phase["name"]: phase for phase in REPORT["phases"]}
        self.assertEqual(REPORT["interpretation"]["dominant_phase"], "vbo_attachment")
        self.assertEqual(phases["vbo_attachment"]["estimated_adjusted_share_percent"], 91.08)

    def test_diagnostic_is_correct_restored_and_not_promoted(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertEqual(REPORT["corpus"]["internal_phases"], 3016)
        self.assertEqual(REPORT["accounting"]["per_sample_negative_quantization_us"], 7)
        self.assertFalse(REPORT["interpretation"]["production_optimization_selected"])
        self.assertFalse(REPORT["production_policy_changed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["timing_overlays_retained_in_active_sources"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertEqual(
            REPORT["production_build_restored_sha256"],
            "576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099",
        )
        self.assertIn("WP1287", REPORT["pending_hardware_checkpoint"])


if __name__ == "__main__":
    unittest.main()
