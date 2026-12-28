import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
BUILD = (
    ROOT / "scripts/build-openmw-fused-dds-unbuffered-interaction-wp1269.sh"
).read_text(encoding="utf-8")
FUSED_PATCH = (
    ROOT / "overlays/openscenegraph-3.6.5/wp1267-ps3-fused-dds-payload-read.patch"
).read_text(encoding="utf-8")
UNBUFFERED_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader.patch"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
PACKAGE = (
    ROOT / "scripts/package-openmw-fused-dds-unbuffered-interaction-nativepack-wp1269.sh"
).read_text(encoding="utf-8")
STAGE = (
    ROOT / "scripts/stage-fused-dds-unbuffered-interaction-rpcs3-wp1269.ps1"
).read_text(encoding="utf-8")
RUN = (
    ROOT / "scripts/run-fused-dds-unbuffered-interaction-rpcs3-wp1269.ps1"
).read_text(encoding="utf-8")
PRODUCTION_BUILD = (
    ROOT
    / "scripts/build-openmw-fused-dds-unbuffered-interaction-production-wp1269.sh"
).read_text(encoding="utf-8")
PRODUCTION_PACKAGE = (
    ROOT
    / "scripts/package-openmw-fused-dds-unbuffered-interaction-production-nativepack-wp1269.sh"
).read_text(encoding="utf-8")
PRODUCTION_STAGE = (
    ROOT
    / "scripts/stage-fused-dds-unbuffered-interaction-production-rpcs3-wp1269.ps1"
).read_text(encoding="utf-8")
PRODUCTION_RUN = (
    ROOT
    / "scripts/run-fused-dds-unbuffered-interaction-production-rpcs3-wp1269.ps1"
).read_text(encoding="utf-8")


class Wp1269FusedDdsUnbufferedInteractionTests(unittest.TestCase):
    def test_candidate_is_the_explicit_interaction(self):
        self.assertIn("wp1267-ps3-fused-dds-payload-read.patch", BUILD)
        self.assertIn("build-openmw-unbuffered-shared-bsa-reader-wp1268.sh", BUILD)
        self.assertIn("requestedPayloadBytes = sizeWithMipmaps", FUSED_PATCH)
        self.assertIn("std::setvbuf(nativeHandle, nullptr, _IONBF, 0)", UNBUFFERED_PATCH)

    def test_tenth_packaging_marker_is_supported(self):
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_EXTRA10_MARKER", BASE_PACKAGE)
        self.assertIn("extra10_marker", BASE_PACKAGE)
        self.assertIn("OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1", PACKAGE)
        self.assertIn("OPENMW_PS3_WP1267_FUSED_DDS_PAYLOAD schema=1", PACKAGE)

    def test_runner_requires_both_sides_of_the_interaction(self):
        self.assertIn("same_177_stream_identity_passed", RUN)
        self.assertIn("$candidatePrefix.calls -eq 199", RUN)
        self.assertIn("$controlPrefix.calls -eq 219", RUN)
        self.assertIn("$candidatePrefix.bytes -eq $comparisonBytes", RUN)
        self.assertIn("$modeMatches.Count -eq 1", RUN)
        self.assertIn("$fusedMatches.Count -eq 42", RUN)
        self.assertIn("$fusedRequested -eq 928800", RUN)
        self.assertIn("hardware_package_created = $false", RUN)
        self.assertIn("physical_ps3_evidence = $false", RUN)

    def test_stage_is_based_on_the_accepted_unbuffered_candidate(self):
        self.assertIn("WP-1268-UNBUFFERED-SHARED-BSA-READER", STAGE)
        self.assertIn("shared_bsa_stdio_mode = 'unbuffered'", STAGE)
        self.assertIn("fused_dds_payload_read = $true", STAGE)
        self.assertIn("archive_request_shape_changed = $true", STAGE)
        self.assertIn("dds_decoder_output_contract_changed = $false", STAGE)

    def test_stripped_production_candidate_combines_and_restores_both_layers(self):
        self.assertIn("wp1267-ps3-fused-dds-payload-read-production.patch", PRODUCTION_BUILD)
        self.assertIn("wp1268-ps3-unbuffered-shared-bsa-reader-production.patch", PRODUCTION_BUILD)
        self.assertIn("restore_authoritative_builds", PRODUCTION_BUILD)
        self.assertIn("openmw-wp1269-production-v1-raw.elf", PRODUCTION_PACKAGE)
        self.assertIn("diagnostics_stripped = $true", PRODUCTION_STAGE)
        self.assertIn("fused_dds_payload_read = $true", PRODUCTION_STAGE)
        self.assertIn("OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_UNBUFFERED = '1'", PRODUCTION_RUN)
        for text in (PRODUCTION_STAGE, PRODUCTION_RUN):
            self.assertIn("WP-1269-FUSED-DDS-UNBUFFERED-INTERACTION", text)

    def test_report_records_accepted_interaction_without_hardware_package(self):
        path = ROOT / "reports/renderer/wp1269-fused-dds-unbuffered-interaction.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1269-FUSED-DDS-UNBUFFERED-INTERACTION")
        self.assertEqual(report["decision"], "accepted")
        self.assertTrue(report["passed_correctness"])
        self.assertTrue(report["passed_performance"])
        self.assertEqual(report["median_comparison"]["prefix_calls"]["candidate"], 199)
        self.assertEqual(report["production_candidate"]["diagnostic_markers_observed"], 0)
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
