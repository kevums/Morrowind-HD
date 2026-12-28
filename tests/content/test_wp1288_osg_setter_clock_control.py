import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1288-ps3-osg-setter-clock-control.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-osg-setter-clock-control-wp1288.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-osg-setter-clock-control-nativepack-wp1288.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-osg-setter-clock-control-rpcs3-wp1288.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-osg-setter-clock-control-rpcs3-wp1288.ps1"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-osg-array-setter-profile-rpcs3-wp1283.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1288-osg-setter-clock-control.json").read_text(
        encoding="utf-8"
    )
)


class Wp1288OsgSetterClockControlTests(unittest.TestCase):
    def test_probe_is_one_adjacent_empty_clock_interval_per_setter(self):
        self.assertIn("mArraySetterClockProbeCount", PATCH)
        self.assertIn("mArraySetterClockProbeUs", PATCH)
        self.assertIn("recordPs3OsgArraySetterClockProbe", PATCH)
        self.assertIn("const Clock::time_point start = Clock::now();", PATCH)
        self.assertIn("Clock::now() - start", PATCH)
        self.assertEqual(PATCH.count("recordPs3OsgArraySetterClockProbe"), 5)
        self.assertIn("OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1", PATCH)

    def test_probe_does_not_change_rendering_or_ownership(self):
        for operation in ("setVertexArray", "setNormalArray", "setColorArray", "setTexCoordArray"):
            self.assertIn(operation, PATCH)
        for forbidden in ("reserve(", "memcpy(", "release()", "setDataVariance"):
            self.assertNotIn(forbidden, PATCH)

    def test_generic_build_and_package_gain_bounded_extension_slots(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA18_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn('if [[ "${extra18_applied}" == "1" ]]', BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA22_MARKER", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA18_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA22_MARKER", PACKAGE)

    def test_package_and_stage_lock_exact_identity(self):
        self.assertIn(
            "489cbcbf082f9574ee0751cd7f83d7982b0df1458003a931874168185ca75a32",
            PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="281100"', PACKAGE)
        self.assertIn(
            "423d77d594be2dd2a3f734e57ca4db9508eb576f4bf3c9db9fb4dd6fe4faadcb",
            STAGE,
        )
        self.assertIn("WP-1283-OSG-ARRAY-SETTER-PROFILE", STAGE)

    def test_base_runner_accepts_exact_derived_identity(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("-ExpectedEbootSha256", RUNNER)
        self.assertIn("WP-1288-OSG-SETTER-CLOCK-CONTROL", RUNNER)

    def test_runner_requires_exact_corpus_and_per_sample_accounting(self):
        self.assertIn("$matches.Count -eq 42", RUNNER)
        self.assertIn("$totals.probes -eq 662", RUNNER)
        self.assertIn("$totals.setters -eq 662", RUNNER)
        for relation in (
            "$probes -ne $setters",
            "$setterUs - $probeUs",
            "$arrayOverheadUs - $setterUs",
            "$outerControlUs - $probeUs",
        ):
            self.assertIn(relation, RUNNER)

    def test_report_reconciles_clock_adjusted_setter_time(self):
        aggregate = REPORT["aggregate"]
        self.assertEqual(
            aggregate["measured_setter_us"] - aggregate["clock_probe_us"],
            aggregate["clock_adjusted_setter_us"],
        )
        self.assertEqual(
            aggregate["array_overhead_us"] - aggregate["measured_setter_us"],
            aggregate["outer_control_us"],
        )
        self.assertEqual(
            aggregate["outer_control_us"] - aggregate["clock_probe_us"],
            aggregate["residual_control_after_clock_probe_us"],
        )
        self.assertEqual(aggregate["clock_probe_share_of_measured_setter_percent"], 2.57)
        self.assertEqual(aggregate["clock_adjusted_share_of_measured_setter_percent"], 97.43)

    def test_result_justifies_internal_osg_profile_not_an_optimization(self):
        interpretation = REPORT["interpretation"]
        self.assertFalse(interpretation["clock_sampling_explains_setter_dominance"])
        self.assertTrue(interpretation["clock_adjusted_setter_work_remains_material"])
        self.assertFalse(interpretation["optimization_selected"])
        required = "\n".join(REPORT["next_measurement"]["required_subphases"])
        for operation in ("dirtyGLObjects", "dirtyBound", "dispatcher", "vertex-buffer-object"):
            self.assertIn(operation, required)

    def test_diagnostic_is_correct_restored_and_not_promoted(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertEqual(REPORT["corpus"]["clock_probes"], REPORT["corpus"]["setters"])
        self.assertFalse(REPORT["production_policy_changed"])
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertEqual(
            REPORT["production_build_restored_sha256"],
            "576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099",
        )
        self.assertIn("WP1287", REPORT["pending_hardware_checkpoint"])


if __name__ == "__main__":
    unittest.main()
