import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1258-ps3-nitrishapedata-phase-timing.patch"
).read_text()
BUILDER = (
    ROOT / "scripts/build-openmw-nitrishapedata-phase-timing-wp1258.sh"
).read_text()
BASE_BUILDER = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text()
RUNNER = (
    ROOT / "scripts/run-nitrishapedata-phase-timing-rpcs3-wp1258.ps1"
).read_text()
BASE_RUNNER = (
    ROOT / "scripts/run-nif-record-class-timing-rpcs3-wp1257.ps1"
).read_text()
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1258-nitrishapedata-phase-timing.json").read_text()
)


class NiTriShapeDataPhaseTimingTests(unittest.TestCase):
    def test_instrumentation_is_ps3_only_bounded_and_diagnostic(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("thread_local Ps3NiTriShapeDataTiming", PATCH)
        self.assertNotIn("std::map", PATCH)
        self.assertNotIn("std::vector<std::uint64_t>", PATCH)
        self.assertFalse(REPORT["production_candidate_warranted"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["nif_parser_behavior_changed"])

    def test_phase_marker_and_three_level_accounting_are_exact(self):
        self.assertIn("OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE schema=1", PATCH)
        for field in (
            "vertices_us=%llu",
            "normals_us=%llu",
            "colors_us=%llu",
            "uv_us=%llu",
            "triangle_indices_us=%llu",
            "outer_residual_us=%llu",
        ):
            self.assertIn(field, PATCH)
        self.assertIn("$geometry -ne [long]$match.Groups['base'].Value", RUNNER)
        self.assertIn("$internal -ne [long]$match.Groups['total'].Value", RUNNER)
        self.assertIn("$outer -ne [long]$match.Groups['outer'].Value", RUNNER)
        self.assertIn("$totals.outer -eq [long]$triClass[0].read_us", RUNNER)

    def test_build_inherits_both_prior_diagnostics(self):
        self.assertIn("build-openmw-nif-record-class-timing-wp1257.sh", BUILDER)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA2_PATCH", BUILDER)
        self.assertIn("extra2_applied", BASE_BUILDER)
        self.assertIn(
            'git -C "${source_root}" apply --recount -R "${extra2_patch}"',
            BASE_BUILDER,
        )

    def test_wp1257_runner_defaults_remain_reproducible(self):
        self.assertIn(
            "ExpectedEbootSha256 = 'f5e068a24ceaa5244f2d4c8a1875443999b31479da413f7c581857863fa96f5a'",
            BASE_RUNNER,
        )
        self.assertIn(
            "ExpectedStageWorkPackage = 'WP-1257-NIF-RECORD-CLASS-TIMING'",
            BASE_RUNNER,
        )
        self.assertIn(
            "OutputWorkPackage = 'WP-1257-NIF-RECORD-CLASS-TIMING-RPCS3'",
            BASE_RUNNER,
        )
        self.assertIn(
            "4b8c3216f9c9d493719e4d797c8da60bd21c6b00d9adddee3b6bf9f6f09ca803",
            RUNNER,
        )

    def test_bulk_arrays_are_stable_hot_region(self):
        stability = REPORT["phase_stability"]
        self.assertEqual(stability["largest_phase_in_each_run"], ["vertices", "vertices", "normals"])
        self.assertGreater(min(stability["bulk_array_share_percent_in_each_run"]), 85)
        self.assertEqual([run["nitrishapedata_outer_us"] for run in REPORT["runs"]], [26047, 40124, 31244])
        self.assertTrue(all(run["correctness_passed"] for run in REPORT["runs"]))
        self.assertTrue(REPORT["passed_correctness"])


if __name__ == "__main__":
    unittest.main()
