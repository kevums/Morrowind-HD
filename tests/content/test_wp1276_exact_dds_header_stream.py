import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1276-ps3-exact-dds-header-stream.patch"
).read_text(encoding="utf-8")
BUILD = (
    ROOT / "scripts/build-openmw-exact-dds-header-stream-wp1276.sh"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-exact-dds-header-stream-nativepack-wp1276.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-exact-dds-header-stream-rpcs3-wp1276.ps1"
).read_text(encoding="utf-8")
RUNNER = (
    ROOT / "scripts/run-exact-dds-header-stream-rpcs3-wp1276.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1276-exact-dds-header-stream.json").read_text(
        encoding="utf-8"
    )
)


class Wp1276ExactDdsHeaderStreamTests(unittest.TestCase):
    def test_only_first_dds_operation_uses_exact_header_threshold(self):
        self.assertIn("sPs3ExactDdsHeaderBytes = 128", PATCH)
        self.assertIn("mPs3Route == 1u && mPs3StreamOperation == 0u", PATCH)
        self.assertIn("? sPs3ExactDdsHeaderBytes", PATCH)
        self.assertIn("OPENMW_PS3_WP1276_EXACT_DDS_HEADER_STREAM schema=1", PATCH)

    def test_decoder_and_payload_code_are_untouched(self):
        self.assertNotIn("ReaderWriterDDS.cpp", PATCH)
        self.assertNotIn("requestedPayloadBytes", PATCH)
        self.assertNotIn("DDSURFACEDESC2", PATCH)
        self.assertIn("dds_decoder_read_schedule_changed = $false", STAGE)
        self.assertIn("dds_decoder_output_contract_changed = $false", STAGE)

    def test_thirteenth_openmw_layer_and_seventeenth_package_marker_exist(self):
        self.assertIn("OPENMW_PS3_WP1256_EXTRA13_APPLY_SCRIPT", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_EXTRA13_MARKER", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA17_MARKER", BASE_PACKAGE)
        self.assertIn("wp1276-ps3-exact-dds-header-stream.patch", BUILD)

    def test_package_and_stage_are_identity_locked_diagnostics(self):
        self.assertIn(
            "09be4c42b4c6de537687ed59c1943176105fcb922dea46481d16ad64d70240c6",
            PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA17_MARKER", PACKAGE)
        self.assertIn("3a1a088f8db387dfaa3bc0d9f7c2865d2681f9b5b2932015d140b75922968eee", STAGE)
        self.assertIn("archive_request_shape_changed = $true", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)

    def test_runner_replaces_the_expected_archive_shape(self):
        self.assertIn("$expectedAllHeaderBytes = 256 * 128", RUNNER)
        self.assertIn("$expectedSampleHeaderBytes = 42 * 128", RUNNER)
        self.assertIn("$expectedPrefixCalls = 243", RUNNER)
        self.assertIn("$expectedPrefixBytes = 734976", RUNNER)
        self.assertIn("exact_dds_header_expected_inherited_archive_gate_failure", RUNNER)

    def test_runner_separates_correctness_from_optimization_acceptance(self):
        self.assertIn("$performancePassed = $performanceImproved -and $coreTimeReductionPercent -ge 10.0", RUNNER)
        self.assertNotIn("-and $performancePassed\n$correctnessGate", RUNNER)
        self.assertIn("exact_dds_header_optimization_accepted = $performancePassed", RUNNER)
        self.assertIn("passed = $correctnessGate", RUNNER)

    def test_report_rejects_large_byte_reduction_with_negligible_core_gain(self):
        measurement = REPORT["measurement"]
        self.assertEqual(REPORT["decision"], "rejected")
        self.assertEqual(measurement["sample_byte_reduction_percent"], 97.87)
        self.assertEqual(measurement["header_stream_core_reduction_percent"], 2.3)
        self.assertEqual(measurement["candidate_prefix_calls"], 243)
        self.assertEqual(measurement["dds_total_change_percent"], 7.85)
        self.assertFalse(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
