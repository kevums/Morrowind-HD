import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1259-ps3-nif-buffer-phase-timing.patch"
).read_text()
BUILDER = (
    ROOT / "scripts/build-openmw-nif-buffer-phase-timing-wp1259.sh"
).read_text()
BASE_BUILDER = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text()
PACKAGER = (
    ROOT / "scripts/package-openmw-nif-buffer-phase-timing-nativepack-wp1259.sh"
).read_text()
STAGER = (
    ROOT / "scripts/stage-nif-buffer-phase-timing-rpcs3-wp1259.ps1"
).read_text()
RUNNER = (
    ROOT / "scripts/run-nif-buffer-phase-timing-rpcs3-wp1259.ps1"
).read_text()
BASE_RUNNER = (
    ROOT / "scripts/run-nitrishapedata-phase-timing-rpcs3-wp1258.ps1"
).read_text()
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1259-nif-buffer-phase-timing.json").read_text()
)


class NifBufferPhaseTimingTests(unittest.TestCase):
    def test_instrumentation_is_ps3_only_fixed_and_type_scoped(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("thread_local Ps3NifBufferTiming", PATCH)
        self.assertIn("std::is_same_v<T, osg::Vec2f>", PATCH)
        self.assertIn("std::is_same_v<T, float>", PATCH)
        self.assertNotIn("std::map", PATCH)
        self.assertNotIn("std::vector<std::uint64_t>", PATCH)
        self.assertFalse(REPORT["production_candidate_warranted"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["nif_parser_behavior_changed"])

    def test_marker_and_parent_accounting_contract_are_exact(self):
        self.assertIn("OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1", PATCH)
        for field in (
            "vector_calls=%u",
            "read_calls=%u",
            "vector_bytes=%llu",
            "read_bytes=%llu",
            "resize_us=%llu",
            "stream_us=%llu",
            "endian_us=%llu",
            "residual_us=%llu",
        ):
            self.assertIn(field, PATCH)
        self.assertIn(" normals_us=(?<normals>\\d+)", RUNNER)
        self.assertIn("$vectorCalls -ne $readCalls", RUNNER)
        self.assertIn("$vectorBytes -ne $readBytes", RUNNER)
        self.assertIn("$resize + $stream + $endian + $residual -ne $parent", RUNNER)

    def test_build_inherits_three_prior_diagnostics(self):
        self.assertIn("build-openmw-nitrishapedata-phase-timing-wp1258.sh", BUILDER)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA3_PATCH", BUILDER)
        self.assertIn("extra3_applied", BASE_BUILDER)
        self.assertIn(
            'git -C "${source_root}" apply --recount -R "${extra3_patch}"',
            BASE_BUILDER,
        )

    def test_v5_identity_is_pinned(self):
        self.assertIn("wp1259-nif-buffer-phase-timing-nativepack-v5", PACKAGER)
        self.assertIn(
            "c2cd7f467095e1e87a96073a90c94726fd3fafa839f30db77b5a9bc464739519",
            PACKAGER,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280e78"', PACKAGER)
        self.assertIn(
            "46d37c876c726e1e529147dc41e595233815af932c828830388d733a5eca0220",
            STAGER,
        )
        self.assertIn(
            "46d37c876c726e1e529147dc41e595233815af932c828830388d733a5eca0220",
            RUNNER,
        )

    def test_wp1258_runner_defaults_remain_reproducible(self):
        self.assertIn(
            "ExpectedEbootSha256 = '4b8c3216f9c9d493719e4d797c8da60bd21c6b00d9adddee3b6bf9f6f09ca803'",
            BASE_RUNNER,
        )
        self.assertIn(
            "ExpectedStageWorkPackage = 'WP-1258-NITRISHAPEDATA-PHASE-TIMING'",
            BASE_RUNNER,
        )

    def test_stream_is_stable_dominant_subphase(self):
        stability = REPORT["phase_stability"]
        self.assertEqual(stability["dominant_phase_in_each_run"], ["stream"] * 3)
        self.assertGreater(min(stability["stream_share_percent_in_each_run"]), 36)
        self.assertGreater(min(stability["stream_plus_endian_share_percent_in_each_run"]), 64)
        self.assertEqual([run["buffer_parent_us"] for run in REPORT["runs"]], [34073, 25700, 24996])
        self.assertTrue(all(run["correctness_passed"] for run in REPORT["runs"]))
        self.assertTrue(REPORT["passed_correctness"])

    def test_workload_shape_is_fixed(self):
        self.assertEqual(sum(tag["bytes"] for tag in REPORT["tag_contract"]), 642094)
        self.assertEqual(REPORT["comparison_contract"]["buffer_markers_per_run"], 210)
        self.assertEqual(REPORT["comparison_contract"]["nitrishapedata_records_per_run"], 206)
        self.assertEqual(REPORT["comparison_contract"]["distant_instances_per_run"], 108)


if __name__ == "__main__":
    unittest.main()
