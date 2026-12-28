import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read.patch"
).read_text()
DIAGNOSTIC_PATCH = (
    ROOT
    / "overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read-after-wp1259.patch"
).read_text()
APPLIER = (
    ROOT / "scripts/apply-openmw-fused-nif-little-endian-read-wp1261.sh"
).read_text()
BUILD = (
    ROOT / "scripts/build-openmw-fused-nif-little-endian-read-production-wp1261.sh"
).read_text()
DIAGNOSTIC_BUILD = (
    ROOT / "scripts/build-openmw-fused-nif-little-endian-read-timing-wp1261.sh"
).read_text()
PACKAGE = (
    ROOT
    / "scripts/package-openmw-fused-nif-little-endian-read-production-nativepack-wp1261.sh"
).read_text()
DIAGNOSTIC_PACKAGE = (
    ROOT
    / "scripts/package-openmw-fused-nif-little-endian-read-timing-nativepack-wp1261.sh"
).read_text()
STAGE = (
    ROOT / "scripts/stage-fused-nif-little-endian-read-production-rpcs3-wp1261.ps1"
).read_text()
RUNNER = (
    ROOT / "scripts/run-fused-nif-little-endian-read-production-rpcs3-wp1261.ps1"
).read_text()
DIAGNOSTIC_RUNNER = (
    ROOT / "scripts/run-fused-nif-little-endian-read-timing-rpcs3-wp1261.ps1"
).read_text()
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1261-fused-nif-little-endian-read.json").read_text()
)


class FusedNifLittleEndianReadTests(unittest.TestCase):
    def test_production_route_is_ps3_only_and_fixed_width(self):
        self.assertGreaterEqual(PRODUCTION_PATCH.count("#if defined(__PSL1GHT__)"), 10)
        for width in (16, 32, 64):
            self.assertIn(f"readLittleEndian{width}", PRODUCTION_PATCH)
            self.assertIn(f"__builtin_bswap{width}", PRODUCTION_PATCH)
        self.assertIn("Ps3NifMemoryInputStream", PRODUCTION_PATCH)
        self.assertIn("dynamic_cast<Files::Ps3LittleEndianMemBuf*>", PRODUCTION_PATCH)
        self.assertIn("std::memcpy", PRODUCTION_PATCH)

    def test_generic_and_short_read_contracts_are_retained(self):
        self.assertEqual(PRODUCTION_PATCH.count("pIStream->read((char*)dest"), 4)
        self.assertEqual(
            PRODUCTION_PATCH.count(
                "pIStream->setstate(std::ios::eofbit | std::ios::failbit)"
            ),
            2,
        )
        self.assertEqual(PRODUCTION_PATCH.count("if (!ps3FusedRead)"), 4)
        self.assertNotIn("OPENMW_PS3_WP1261_NIF_FUSED_LE_READ", PRODUCTION_PATCH)

    def test_diagnostic_route_accounting_is_exact(self):
        self.assertIn("OPENMW_PS3_WP1261_NIF_FUSED_LE_READ schema=1", DIAGNOSTIC_PATCH)
        for field in ("sample=%u", "tag=%s", "calls=%u", "elements=%llu", "bytes=%llu"):
            self.assertIn(field, DIAGNOSTIC_PATCH)
        self.assertIn("$matches.Count -eq 210", DIAGNOSTIC_RUNNER)
        self.assertIn("$fusedCalls -eq 917", DIAGNOSTIC_RUNNER)
        self.assertIn("$fusedElements -eq 180391", DIAGNOSTIC_RUNNER)
        self.assertIn("$fusedBytes -eq 642094", DIAGNOSTIC_RUNNER)

    def test_production_stack_is_cumulative_and_reversible(self):
        apply_order = [
            BUILD.index("apply-openmw-shared-constrained-bsa-dds-wp1253.sh"),
            BUILD.index("apply-openmw-shared-constrained-bsa-nif-wp1254.sh"),
            BUILD.index("apply-openmw-direct-prebuffer-hash-wp1255.sh"),
            BUILD.index("apply-openmw-fused-nif-little-endian-read-wp1261.sh"),
        ]
        self.assertEqual(apply_order, sorted(apply_order))
        self.assertIn("wp1261_applied", BUILD)
        self.assertIn("git -C \"${source_root}\" apply --recount -R", BUILD)
        self.assertIn("git -C \"${source_root}\" apply --recount --check", APPLIER)
        self.assertIn("OPENMW_PS3_WP1261_NIF_FUSED_LE_READ", BUILD)

    def test_v3_diagnostic_and_production_identities_are_pinned(self):
        self.assertIn(
            "ab279fcf9533eba6a7e169a803666b42d25d844460fe417740508cb4f7576e01",
            DIAGNOSTIC_PACKAGE,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280fc8"', DIAGNOSTIC_PACKAGE)
        self.assertIn("nativepack-v3", DIAGNOSTIC_BUILD)
        self.assertIn(
            "1792ed43b3a072abe0bd9979f07a4eb67249dbc83792c307223df0b19d3135a1",
            PACKAGE,
        )
        self.assertIn('expected_opd_size="280f50"', PACKAGE)
        for script in (STAGE, RUNNER):
            self.assertIn(
                "9279b0e9aea7314ac067ed15ea729ecbbd76153e81a85a6d7be4a2433bdcfc23",
                script,
            )

    def test_production_runner_requires_rendering_and_stripped_probes(self):
        for field in (
            "direct_save_read_observed",
            "compact_water_grid_observed",
            "shared_water_frames_observed",
            "stereo_fixed_ui_gate_passed",
            "total_object_instances_accepted",
            "memory_floor_passed",
        ):
            self.assertIn(field, RUNNER)
        self.assertIn("software_cursor_enable_markers", RUNNER)
        self.assertIn("semantic_texture_type_cache_markers", RUNNER)
        self.assertIn("diagnosticMarkersObserved.Count -eq 0", RUNNER)
        self.assertIn("hardware_package_created = $false", RUNNER)

    def test_three_run_median_accepts_candidate(self):
        self.assertTrue(REPORT["candidate_accepted"])
        self.assertTrue(REPORT["production_candidate_warranted"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertEqual(len(REPORT["candidate_runs"]), 3)
        comparison = REPORT["median_comparison"]["stream_plus_endian_us"]
        self.assertEqual(comparison["control"], 16809)
        self.assertEqual(comparison["candidate"], 4883)
        self.assertEqual(comparison["reduction_percent"], 70.95)
        self.assertTrue(REPORT["passed_correctness"])
        self.assertTrue(REPORT["passed_performance"])

    def test_every_accepted_run_preserves_exact_workload(self):
        for run in REPORT["candidate_runs"]:
            self.assertEqual(run["fused_route_markers"], 210)
            self.assertEqual(run["fused_route_calls"], 917)
            self.assertEqual(run["fused_route_elements"], 180391)
            self.assertEqual(run["fused_route_bytes"], 642094)
            self.assertTrue(run["correctness_passed"])
            self.assertGreaterEqual(run["combined_reduction_percent"], 69.52)
        production = REPORT["production_candidate"]
        self.assertTrue(production["diagnostics_stripped"])
        self.assertTrue(production["rpcs3_passed"])
        self.assertEqual(production["distant_instances"], 108)
        self.assertEqual(production["diagnostic_markers_observed"], 0)


if __name__ == "__main__":
    unittest.main()
