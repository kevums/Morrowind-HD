import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader.patch"
).read_text(encoding="utf-8")
PRODUCTION_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader-production.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (ROOT / "scripts/build-openmw-nif-parse-phase-timing-wp1256.sh").read_text(
    encoding="utf-8"
)
BASE_PACKAGE = (
    ROOT / "scripts/package-openmw-nif-parse-phase-timing-nativepack-wp1256.sh"
).read_text(encoding="utf-8")
APPLY = (ROOT / "scripts/apply-openmw-unbuffered-shared-bsa-reader-wp1268.sh").read_text(
    encoding="utf-8"
)
BUILD = (ROOT / "scripts/build-openmw-unbuffered-shared-bsa-reader-wp1268.sh").read_text(
    encoding="utf-8"
)
PRODUCTION_BUILD = (
    ROOT / "scripts/build-openmw-unbuffered-shared-bsa-reader-production-wp1268.sh"
).read_text(encoding="utf-8")
PRODUCTION_PACKAGE = (
    ROOT / "scripts/package-openmw-unbuffered-shared-bsa-reader-production-nativepack-wp1268.sh"
).read_text(encoding="utf-8")
PRODUCTION_STAGE = (
    ROOT / "scripts/stage-unbuffered-shared-bsa-reader-production-rpcs3-wp1268.ps1"
).read_text(encoding="utf-8")
PRODUCTION_RUN = (
    ROOT / "scripts/run-unbuffered-shared-bsa-reader-production-rpcs3-wp1268.ps1"
).read_text(encoding="utf-8")
PRODUCTION_BASE_RUN = (
    ROOT / "scripts/run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1"
).read_text(encoding="utf-8")


class Wp1268UnbufferedSharedBsaReaderTests(unittest.TestCase):
    def test_unbuffered_api_is_psl1ght_only(self):
        for text in (PATCH, PRODUCTION_PATCH):
            self.assertIn("#if defined(__PSL1GHT__)", text)
            self.assertIn("void setUnbuffered(Handle handle)", text)
            self.assertIn("std::setvbuf(nativeHandle, nullptr, _IONBF, 0)", text)
            self.assertIn('throw std::runtime_error("Failed to disable stdio buffering")', text)

    def test_only_shared_reader_handle_is_changed_immediately_after_open(self):
        for text in (PATCH, PRODUCTION_PATCH):
            self.assertEqual(text.count("File::setUnbuffered(mFile);"), 1)
            self.assertIn(
                "mFile = File::ScopedHandle(File::open(mPath));\n+            File::setUnbuffered(mFile);",
                text,
            )
            self.assertNotIn("requestedPayloadBytes", text)
            self.assertNotIn("mPs3SmallDds", text)

    def test_production_patch_has_no_diagnostic_marker(self):
        self.assertIn("OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1", PATCH)
        self.assertNotIn("OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED", PRODUCTION_PATCH)

    def test_ninth_layer_is_reversible_and_verified(self):
        for text in (BASE_BUILD, BASE_PACKAGE):
            self.assertIn("EXTRA9", text)
            self.assertIn("extra9_marker", text)
        self.assertIn("apply --check --recount", APPLY)
        self.assertIn("EXTRA9_APPLY_SCRIPT", BUILD)
        self.assertIn("OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1", BUILD)
        self.assertIn("build-openmw-small-dds-16k-stream-buffer-wp1266.sh", BUILD)

    def test_runner_contract_when_present(self):
        run_path = ROOT / "scripts/run-unbuffered-shared-bsa-reader-rpcs3-wp1268.ps1"
        if not run_path.exists():
            self.skipTest("WP1268 runner is written after native image identity is known")
        run = run_path.read_text(encoding="utf-8")
        self.assertIn("same_177_stream_identity_passed", run)
        self.assertIn("$candidatePrefix.calls -eq 219", run)
        self.assertIn("$candidatePrefix.bytes -eq $comparisonBytes", run)
        self.assertIn("archive_request_shape_changed = $false", run)
        self.assertIn("hardware_package_created = $false", run)
        self.assertIn("physical_ps3_evidence = $false", run)
        self.assertIn("candidate_set_changed = $false", run)
        self.assertIn("[switch] $AnalyzeExisting", run)

    def test_stripped_production_candidate_is_cumulative_and_gated(self):
        self.assertIn("wp1268-ps3-unbuffered-shared-bsa-reader-production.patch", PRODUCTION_BUILD)
        self.assertIn("build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh", PRODUCTION_BUILD)
        self.assertIn("openmw-wp1268-production-v1-raw.elf", PRODUCTION_PACKAGE)
        self.assertIn("WP-1266-SMALL-DDS-16K-STREAM-BUFFER-PRODUCTION-CANDIDATE", PRODUCTION_STAGE)
        self.assertIn("shared_bsa_stdio_mode = 'unbuffered'", PRODUCTION_STAGE)
        self.assertIn("diagnostics_stripped = $true", PRODUCTION_STAGE)
        self.assertIn("OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_UNBUFFERED = '1'", PRODUCTION_RUN)
        for text in (PRODUCTION_STAGE, PRODUCTION_BASE_RUN):
            self.assertIn("hardware_package_created = $false", text)
            self.assertIn("physical_ps3_evidence = $false", text)

    def test_report_records_decision_when_present(self):
        report_path = ROOT / "reports/renderer/wp1268-unbuffered-shared-bsa-reader.json"
        if not report_path.exists():
            self.skipTest("WP1268 report is written after replicated RPCS3 evidence")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["work_package"], "WP-1268-UNBUFFERED-SHARED-BSA-READER")
        self.assertIn(report["decision"], {"accepted", "rejected"})
        self.assertFalse(report["hardware_package_created"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
