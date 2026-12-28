import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1260-ps3-direct-nif-streambuf-read.patch"
).read_text()
DIAGNOSTIC_PATCH = (
    ROOT
    / "overlays/openmw-0.51.0/wp1260-ps3-direct-nif-streambuf-read-after-wp1259.patch"
).read_text()
BUILDER = (
    ROOT / "scripts/build-openmw-direct-nif-streambuf-read-timing-wp1260.sh"
).read_text()
BASE_BUILDER = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text()
PACKAGER = (
    ROOT
    / "scripts/package-openmw-direct-nif-streambuf-read-timing-nativepack-wp1260.sh"
).read_text()
STAGER = (
    ROOT / "scripts/stage-direct-nif-streambuf-read-timing-rpcs3-wp1260.ps1"
).read_text()
RUNNER = (
    ROOT / "scripts/run-direct-nif-streambuf-read-timing-rpcs3-wp1260.ps1"
).read_text()
BASE_RUNNER = (
    ROOT / "scripts/run-nif-buffer-phase-timing-rpcs3-wp1259.ps1"
).read_text()
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1260-direct-nif-streambuf-read.json").read_text()
)


class DirectNifStreambufReadTests(unittest.TestCase):
    def test_candidate_is_ps3_only_and_preserves_host_route(self):
        self.assertEqual(PRODUCTION_PATCH.count("#if defined(__PSL1GHT__)"), 2)
        self.assertEqual(PRODUCTION_PATCH.count("ps3Buffer->sgetn"), 2)
        self.assertEqual(PRODUCTION_PATCH.count("#else\n         pIStream->read"), 2)
        self.assertEqual(
            PRODUCTION_PATCH.count(
                "pIStream->setstate(std::ios::eofbit | std::ios::failbit)"
            ),
            2,
        )

    def test_diagnostic_route_is_exact_and_bounded(self):
        self.assertIn("OPENMW_PS3_WP1260_NIF_DIRECT_READ schema=1", DIAGNOSTIC_PATCH)
        for field in ("sample=%u", "tag=%s", "calls=%u", "bytes=%llu"):
            self.assertIn(field, DIAGNOSTIC_PATCH)
        self.assertIn("$matches.Count -eq 210", RUNNER)
        self.assertIn("$directCalls -eq 917", RUNNER)
        self.assertIn("$directBytes -eq 642094", RUNNER)
        self.assertIn("$sampleCoverage", RUNNER)
        self.assertIn("$accountingPassed", RUNNER)

    def test_build_stack_has_a_fourth_scoped_overlay_hook(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA4_PATCH", BUILDER)
        self.assertIn("extra4_applied", BASE_BUILDER)
        self.assertIn(
            'git -C "${source_root}" apply --recount -R "${extra4_patch}"',
            BASE_BUILDER,
        )

    def test_diagnostic_identity_is_pinned(self):
        self.assertIn(
            "0baa274ed2652c105bd8b396da91602eb10a9dacbfbb694cab13673a8027e7ae",
            PACKAGER,
        )
        self.assertIn('OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE="280e78"', PACKAGER)
        self.assertIn(
            "1a0c472211abba36858326a9231fa5680232d43120093cd736a7294ac6a23287",
            STAGER,
        )
        self.assertIn(
            "1a0c472211abba36858326a9231fa5680232d43120093cd736a7294ac6a23287",
            RUNNER,
        )

    def test_wp1259_runner_defaults_are_overrideable_but_pinned(self):
        self.assertIn("ExpectedEbootSha256", BASE_RUNNER)
        self.assertIn("ExpectedStageWorkPackage", BASE_RUNNER)
        self.assertIn("RunnerWorkPackage", BASE_RUNNER)
        self.assertIn("ResultWorkPackagePrefix", BASE_RUNNER)
        self.assertIn(
            "46d37c876c726e1e529147dc41e595233815af932c828830388d733a5eca0220",
            BASE_RUNNER,
        )

    def test_candidate_is_rejected_on_three_run_median(self):
        self.assertEqual(REPORT["decision"], "rejected_performance_regression")
        self.assertFalse(REPORT["candidate_accepted"])
        self.assertFalse(REPORT["production_candidate_warranted"])
        self.assertFalse(REPORT["hardware_package_created"])
        comparison = REPORT["median_comparison"]
        self.assertEqual(comparison["stream_us"]["control"], 9759)
        self.assertEqual(comparison["stream_us"]["candidate"], 9915)
        self.assertGreater(comparison["stream_us"]["candidate_change_percent"], 0)
        self.assertGreater(
            comparison["buffer_parent_us"]["candidate"],
            comparison["buffer_parent_us"]["control"],
        )
        self.assertTrue(REPORT["passed_correctness"])
        self.assertFalse(REPORT["passed_performance"])

    def test_workload_and_route_accounting_are_exact_in_every_run(self):
        contract = REPORT["comparison_contract"]
        self.assertEqual(contract["buffer_bytes_per_run"], 642094)
        self.assertEqual(contract["distant_instances_per_run"], 108)
        self.assertEqual(len(REPORT["candidate_runs"]), 3)
        for run in REPORT["candidate_runs"]:
            self.assertEqual(run["direct_route_markers"], 210)
            self.assertEqual(run["direct_route_calls"], 917)
            self.assertEqual(run["direct_route_bytes"], 642094)
            self.assertTrue(run["correctness_passed"])


if __name__ == "__main__":
    unittest.main()
