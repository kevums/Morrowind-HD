import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1255-direct-prebuffer-hash.json").read_text()
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch"
).read_text()
TIMING_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash-timing.patch"
).read_text()
BUILDER = (ROOT / "scripts/build-openmw-direct-prebuffer-hash-wp1255.sh").read_text()
RUNNER = (ROOT / "scripts/run-direct-prebuffer-hash-rpcs3-wp1255.ps1").read_text()
BASE_RUNNER = (
    ROOT / "scripts/run-shared-constrained-bsa-nif-rpcs3-wp1254.ps1"
).read_text()
FIXTURE = (
    ROOT / "tests/content/fixtures/wp1255_hash_equivalence.cpp"
).read_text()
VERIFIER = (
    ROOT / "scripts/verify-openmw-direct-prebuffer-hash-equivalence-wp1255.sh"
).read_text()


class DirectPrebufferHashTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_keeps_fallback(self):
        self.assertIn("#if defined(__PSL1GHT__)", PRODUCTION_PATCH)
        self.assertIn("getHashBytes(std::string_view value)", PRODUCTION_PATCH)
        self.assertIn("Files::getHash(mFilename, *stream)", PRODUCTION_PATCH)
        implementation = REPORT["implementation"]
        self.assertFalse(implementation["hash_algorithm_changed"])
        self.assertFalse(implementation["hash_identity_changed"])
        self.assertFalse(implementation["nif_parser_changed"])
        self.assertFalse(implementation["non_ps3_behavior_changed"])

    def test_direct_hash_preserves_4096_byte_seed_chain(self):
        self.assertIn("constexpr std::size_t blockSize = 4096", PRODUCTION_PATCH)
        self.assertIn("hash.data(), blockHash.data()", PRODUCTION_PATCH)
        self.assertIn("hash = blockHash", PRODUCTION_PATCH)
        self.assertIn("value.remove_prefix(count)", PRODUCTION_PATCH)
        self.assertEqual(REPORT["implementation"]["hash_block_bytes"], 4096)

    def test_existing_prebuffer_is_reused_without_extra_payload_copy(self):
        self.assertIn("result.mHash = Files::getHashBytes(bytes)", PRODUCTION_PATCH)
        self.assertIn("std::move(bytes)", PRODUCTION_PATCH)
        self.assertEqual(
            PRODUCTION_PATCH.count("std::string bytes(static_cast<std::size_t>(bytesLeft)"),
            1,
        )

    def test_native_equivalence_fixture_covers_boundaries_and_limit(self):
        equivalence = REPORT["native_equivalence"]
        self.assertTrue(equivalence["passed"])
        self.assertEqual(equivalence["cases"], 11)
        for size in (0, 1, 4095, 4096, 4097, 204380, 262144):
            self.assertIn(size, equivalence["sizes_bytes"])
        self.assertIn("streamHash != directHash", FIXTURE)
        self.assertIn("stream.tellg() != std::streampos(0)", FIXTURE)
        self.assertIn("-D__PSL1GHT__", VERIFIER)

    def test_build_is_cumulative_through_wp1254(self):
        self.assertIn("apply-openmw-shared-constrained-bsa-dds-wp1253.sh", BUILDER)
        self.assertIn("apply-openmw-shared-constrained-bsa-nif-wp1254.sh", BUILDER)
        self.assertIn("apply-openmw-direct-prebuffer-hash-wp1255.sh", BUILDER)
        self.assertIn("direct_prebuffer_hash=%u", BUILDER)

    def test_wp1254_runner_defaults_remain_reproducible(self):
        self.assertIn(
            "ExpectedEbootSha256 = 'e61f3e53c9de1e2517e88ab55ae6b53d35eafa0dc27361036a79686197f0e8bd'",
            BASE_RUNNER,
        )
        self.assertIn(
            "ExpectedStageWorkPackage = 'WP-1254-SHARED-CONSTRAINED-BSA-NIF-CANDIDATE'",
            BASE_RUNNER,
        )
        self.assertIn(
            "OutputWorkPackage = 'WP-1254-SHARED-CONSTRAINED-BSA-NIF-RPCS3'",
            BASE_RUNNER,
        )

    def test_runtime_proves_direct_path_for_every_measured_nif(self):
        self.assertIn("direct_prebuffer_hash=(?<direct>[01])", RUNNER)
        correctness = REPORT["correctness"]
        self.assertEqual(correctness["direct_hash_samples_per_run"], 42)
        self.assertEqual(correctness["direct_hash_bytes_per_run"], 736620)
        for run in REPORT["candidate_runs"]:
            self.assertEqual(run["direct_hash_samples"], 42)
            self.assertEqual(run["direct_hash_bytes"], 736620)

    def test_targeted_hash_median_improves(self):
        self.assertGreater(
            REPORT["median_change_percent"]["nif_hash_reduction"], 15
        )
        self.assertLess(
            REPORT["candidate_medians_microseconds"]["nif_hash"],
            REPORT["control_medians_microseconds"]["nif_hash"],
        )
        for run in REPORT["candidate_runs"]:
            self.assertLess(
                run["nif_hash_microseconds"],
                REPORT["control_medians_microseconds"]["nif_hash"],
            )

    def test_all_runs_preserve_renderer_and_memory_correctness(self):
        correctness = REPORT["correctness"]
        self.assertEqual(correctness["runs_passed"], 3)
        self.assertEqual(correctness["fatal_lines_total"], 0)
        self.assertEqual(correctness["distant_object_instances_per_run"], 108)
        self.assertTrue(correctness["ordinary_save_read_per_run"])
        self.assertTrue(correctness["compact_water_per_run"])
        self.assertTrue(correctness["stereo_fixed_ui_per_run"])
        self.assertGreaterEqual(
            correctness["minimum_available_bytes_floor"],
            correctness["required_memory_floor_bytes"],
        )

    def test_acceptance_is_scoped_and_not_a_hardware_claim(self):
        self.assertEqual(
            REPORT["decision"], "accepted_for_next_hardware_stable_baseline"
        )
        self.assertGreater(
            REPORT["median_change_percent"]["resource_chain_increase"], 0
        )
        self.assertFalse(REPORT["production_overlay_applied"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])
        self.assertFalse(REPORT["physical_performance_claimed"])
        self.assertFalse(REPORT["whole_frame_performance_claimed"])
        self.assertIn("WP1251 v2.28", REPORT["pending_hardware_gate"])
        self.assertIn("WP1248 failure transition", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
