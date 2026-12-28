import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1257-ps3-nif-record-class-timing.patch").read_text()
BUILDER = (ROOT / "scripts/build-openmw-nif-record-class-timing-wp1257.sh").read_text()
BASE_BUILDER = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text()
RUNNER = (ROOT / "scripts/run-nif-record-class-timing-rpcs3-wp1257.ps1").read_text()
BASE_RUNNER = (ROOT / "scripts/run-nif-parse-phase-timing-rpcs3-wp1256.ps1").read_text()
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1257-nif-record-class-timing.json").read_text()
)


class NifRecordClassTimingTests(unittest.TestCase):
    def test_counters_are_bounded_and_add_no_read_clock(self):
        self.assertIn("sRecordTypeTimingCount", PATCH)
        self.assertIn("RC_WaterShaderProperty", PATCH)
        self.assertIn("std::array<std::uint64_t", PATCH)
        self.assertIn("std::array<std::uint32_t", PATCH)
        self.assertNotIn("std::map", PATCH)
        added = "\n".join(
            line[1:]
            for line in PATCH.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )
        self.assertNotIn("Ps3ReaderClock::now()", added)
        self.assertEqual(REPORT["instrumentation"]["bounded_counter_bytes"], 3408)

    def test_per_sample_output_has_exact_identity_fields(self):
        self.assertIn("OPENMW_PS3_WP1257_NIF_RECORD_CLASS schema=1", PATCH)
        for field in ("sample=%u", "type=%u", "count=%u", "read_us=%llu"):
            self.assertIn(field, PATCH)
        self.assertIn("$sampleCounts[$sample]", RUNNER)
        self.assertIn("$sampleRead[$sample]", RUNNER)
        self.assertIn("$totalCount -eq 980", RUNNER)
        self.assertIn("$totalRead -eq [long]$result.nif_parse_read_sum_us", RUNNER)

    def test_build_inherits_wp1256_with_explicit_extra_patch(self):
        self.assertIn("build-openmw-nif-parse-phase-timing-wp1256.sh", BUILDER)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA_PATCH", BUILDER)
        self.assertIn("extra_applied", BASE_BUILDER)
        self.assertIn("git -C \"${source_root}\" apply --recount -R \"${extra_patch}\"", BASE_BUILDER)

    def test_wp1256_runner_defaults_are_preserved(self):
        self.assertIn(
            "ExpectedEbootSha256 = 'fc489469401cac4f7546b3f6014a56bf39bac579eb2e85ed6e8410fe4c4cb469'",
            BASE_RUNNER,
        )
        self.assertIn(
            "ExpectedStageWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING'",
            BASE_RUNNER,
        )
        self.assertIn(
            "OutputWorkPackage = 'WP-1256-NIF-PARSE-PHASE-TIMING-RPCS3'",
            BASE_RUNNER,
        )
        self.assertIn(
            "ExpectedEbootSha256 = 'f5e068a24ceaa5244f2d4c8a1875443999b31479da413f7c581857863fa96f5a'",
            RUNNER,
        )
        self.assertIn(
            "OutputWorkPackage = 'WP-1257-NIF-RECORD-CLASS-TIMING-RPCS3'",
            RUNNER,
        )

    def test_dominant_class_is_stable_and_diagnostic_only(self):
        dominant = REPORT["dominant_stability"]
        self.assertEqual(dominant["record_type"], 266)
        self.assertEqual(dominant["name"], "RC_NiTriShapeData")
        self.assertEqual(dominant["rank_in_each_run"], [1, 1, 1])
        self.assertGreater(min(dominant["payload_share_percent_in_each_run"]), 55)
        self.assertFalse(REPORT["production_candidate_warranted"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertTrue(REPORT["passed_correctness"])


if __name__ == "__main__":
    unittest.main()
