import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer.patch").read_text(
    encoding="utf-8"
)
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer-production.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text(encoding="utf-8")
BASE_PACKAGE = (ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-small-dds-16k-stream-buffer-wp1266.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-small-dds-16k-stream-buffer-rpcs3-wp1266.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-small-dds-16k-stream-buffer-rpcs3-wp1266.ps1").read_text(encoding="utf-8")
PRODUCTION_BUILD = (
    ROOT / "scripts/build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh"
).read_text(encoding="utf-8")
PRODUCTION_PACKAGE = (
    ROOT / "scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
).read_text(encoding="utf-8")
PRODUCTION_STAGE = (
    ROOT / "scripts/stage-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1"
).read_text(encoding="utf-8")
PRODUCTION_RUN = (
    ROOT / "scripts/run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1"
).read_text(encoding="utf-8")


class Wp1266SmallDds16kStreamBufferTests(unittest.TestCase):
    def test_candidate_is_small_dds_only(self):
        self.assertIn("sPs3SmallDdsStreamBufferBytes = 16384", PATCH)
        self.assertIn("sPs3DefaultStreamBufferBytes = 8192", PATCH)
        self.assertGreaterEqual(PATCH.count("mPs3Route == 1u && mSize <= sPs3SmallDdsStreamBufferBytes"), 2)
        self.assertIn("char mBuffer[16384]", PATCH)
        self.assertIn("char mBuffer[8192]", PATCH)

    def test_candidate_does_not_prebuffer_or_amplify_large_dds_by_policy(self):
        self.assertNotIn("std::istringstream", PATCH)
        self.assertNotIn("std::string bytes", PATCH)
        self.assertNotIn("512 * 1024", PATCH)
        self.assertIn(": sPs3DefaultStreamBufferBytes", PATCH)

    def test_eighth_layer_is_reversible_and_verified(self):
        for text in (BASE_BUILD, BASE_PACKAGE):
            self.assertIn("EXTRA8", text)
            self.assertIn("extra8_marker", text)
        self.assertIn("EXTRA8_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1", BUILD)

    def test_runner_uses_same_stream_identity_and_exact_byte_gate(self):
        self.assertIn("same_156_stream_identity_passed", RUN)
        self.assertIn("$candidatePrefix.calls -eq 180", RUN)
        self.assertIn("$candidatePrefix.bytes -eq 1224032", RUN)
        self.assertIn("prefix_byte_change", RUN)
        self.assertIn("performance_gate_pending_replicates = $true", RUN)
        self.assertIn("[switch] $AnalyzeExisting", RUN)

    def test_stage_and_runner_make_no_hardware_claim(self):
        for text in (STAGE, RUN, PRODUCTION_STAGE, PRODUCTION_RUN):
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)
            self.assertIn("candidate_set_changed = $false", text)

    def test_stripped_production_candidate_keeps_policy_narrow(self):
        self.assertIn("sPs3SmallDdsStreamLimit = 16 * 1024", PRODUCTION_PATCH)
        self.assertIn("bool mPs3SmallDds = false", PRODUCTION_PATCH)
        self.assertIn("mPs3SmallDds ? sizeof(mBuffer) : 8192", PRODUCTION_PATCH)
        self.assertNotIn("OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1", PRODUCTION_PATCH)
        for work_package in ("wp1253", "wp1254", "wp1255", "wp1261", "wp1266"):
            self.assertIn(work_package, PRODUCTION_BUILD.lower())
        self.assertIn("expected_openmw_sha256", PRODUCTION_BUILD)
        self.assertIn('cp -p "${backup_root}/openmw" "${build_root}/openmw"', PRODUCTION_BUILD)

    def test_production_packaging_and_rpc_gate_are_explicit(self):
        self.assertIn("verify_ps3_inline_savres.py", PRODUCTION_PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PRODUCTION_PACKAGE)
        self.assertIn("diagnostics_stripped = $true", PRODUCTION_STAGE)
        self.assertIn("small_dds_16k_stream_buffer = $true", PRODUCTION_STAGE)
        self.assertIn("small_dds_policy_contract_passed", PRODUCTION_RUN)
        self.assertIn("diagnostic_markers_observed", PRODUCTION_RUN)
        self.assertIn("[switch] $AnalyzeExisting", PRODUCTION_RUN)

    def test_report_records_decision_when_present(self):
        report_path = ROOT / "reports/renderer/wp1266-small-dds-16k-stream-buffer.json"
        if not report_path.exists():
            self.skipTest("WP1266 report is written after replicated RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1266-SMALL-DDS-16K-STREAM-BUFFER")
        self.assertIn(report["decision"], {"accepted", "rejected"})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])
        self.assertTrue(report["candidate_accepted"])
        self.assertTrue(report["production_candidate_validated_in_rpcs3"])
        self.assertTrue(report["passed_correctness"])
        self.assertTrue(report["passed_performance"])
        self.assertEqual(report["comparison_contract"]["control_prefix_calls"], 227)
        self.assertEqual(report["comparison_contract"]["candidate_prefix_calls"], 180)
        self.assertEqual(report["comparison_contract"]["prefix_byte_change"], 0)
        self.assertTrue(report["production_candidate"]["rpcs3_passed"])


if __name__ == "__main__":
    unittest.main()
