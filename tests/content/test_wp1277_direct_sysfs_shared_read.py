import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
DIAGNOSTIC_PATCH = (
    ROOT / "overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read.patch"
).read_text(encoding="utf-8")
PRODUCTION_PATCH = (
    ROOT
    / "overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read-production.patch"
).read_text(encoding="utf-8")
BASE_BUILD = (
    ROOT / "scripts/build-openmw-small-dds-16k-stream-buffer-production-wp1266.sh"
).read_text(encoding="utf-8")
BASE_PACKAGE = (
    ROOT
    / "scripts/package-openmw-small-dds-16k-stream-buffer-production-nativepack-wp1266.sh"
).read_text(encoding="utf-8")
BASE_RUNNER = (
    ROOT / "scripts/run-small-dds-16k-stream-buffer-production-rpcs3-wp1266.ps1"
).read_text(encoding="utf-8")
DIAGNOSTIC_PACKAGE = (
    ROOT / "scripts/package-openmw-direct-sysfs-shared-read-nativepack-wp1277.sh"
).read_text(encoding="utf-8")
DIAGNOSTIC_STAGE = (
    ROOT / "scripts/stage-direct-sysfs-shared-read-rpcs3-wp1277.ps1"
).read_text(encoding="utf-8")
DIAGNOSTIC_RUNNER = (
    ROOT / "scripts/run-direct-sysfs-shared-read-rpcs3-wp1277.ps1"
).read_text(encoding="utf-8")
PRODUCTION_BUILD = (
    ROOT / "scripts/build-openmw-direct-sysfs-shared-read-production-wp1277.sh"
).read_text(encoding="utf-8")
PRODUCTION_PACKAGE = (
    ROOT
    / "scripts/package-openmw-direct-sysfs-shared-read-production-nativepack-wp1277.sh"
).read_text(encoding="utf-8")
PRODUCTION_STAGE = (
    ROOT / "scripts/stage-direct-sysfs-shared-read-production-rpcs3-wp1277.ps1"
).read_text(encoding="utf-8")
PRODUCTION_RUNNER = (
    ROOT / "scripts/run-direct-sysfs-shared-read-production-rpcs3-wp1277.ps1"
).read_text(encoding="utf-8")
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1277-direct-sysfs-shared-read.json").read_text(
        encoding="utf-8"
    )
)


class Wp1277DirectSysFsSharedReadTests(unittest.TestCase):
    def test_diagnostic_uses_native_ps3_io_under_the_existing_handle(self):
        self.assertIn("#include <lv2/sysfs.h>", DIAGNOSTIC_PATCH)
        self.assertIn("fileno(nativeHandle)", DIAGNOSTIC_PATCH)
        self.assertIn("sysFsLseek(", DIAGNOSTIC_PATCH)
        self.assertIn("sysFsRead(", DIAGNOSTIC_PATCH)
        self.assertIn("resultingPosition != static_cast<u64>(position)", DIAGNOSTIC_PATCH)
        self.assertIn("OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1", DIAGNOSTIC_PATCH)

    def test_request_shape_and_reader_ownership_are_unchanged(self):
        self.assertIn("File::seekUnbufferedNative(mFile, position);", DIAGNOSTIC_PATCH)
        self.assertIn(
            "File::readUnbufferedNative(mFile, destination, count);", DIAGNOSTIC_PATCH
        )
        self.assertNotIn("bsafile.cpp", DIAGNOSTIC_PATCH)
        self.assertNotIn("ReaderWriterDDS.cpp", DIAGNOSTIC_PATCH)
        self.assertNotIn("mMutex", DIAGNOSTIC_PATCH)
        self.assertNotIn("mPosition += amount", DIAGNOSTIC_PATCH)

    def test_production_patch_has_no_diagnostic_instrumentation(self):
        self.assertIn("sysFsLseek(", PRODUCTION_PATCH)
        self.assertIn("sysFsRead(", PRODUCTION_PATCH)
        self.assertNotIn("OPENMW_PS3_WP1277", PRODUCTION_PATCH)
        self.assertNotIn("Ps3IoTiming", PRODUCTION_PATCH)
        self.assertNotIn("chrono", PRODUCTION_PATCH)

    def test_production_builder_supports_ordered_second_overlay_and_rollback(self):
        self.assertIn("OPENMW_PS3_WP1266_PRODUCTION_EXTRA2_PATCH", BASE_BUILD)
        self.assertIn('if [[ "${extra2_applied}" == "1" ]]', BASE_BUILD)
        self.assertLess(
            BASE_BUILD.index('if [[ "${extra2_applied}" == "1" ]]'),
            BASE_BUILD.index('if [[ "${extra_applied}" == "1" ]]'),
        )
        self.assertIn("wp1277-ps3-direct-sysfs-shared-read-production.patch", PRODUCTION_BUILD)
        self.assertIn("OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ", BASE_BUILD)
        self.assertIn("OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ", BASE_PACKAGE)

    def test_diagnostic_artifacts_and_runner_are_identity_locked(self):
        self.assertIn(
            "cc44e59901769048c4a457f488fb5e472155f66fd9f087b5321f9b2eadfb3de1",
            DIAGNOSTIC_PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1256_PACKAGE_OPD_SIZE=\"281058\"", DIAGNOSTIC_PACKAGE)
        self.assertIn(
            "89316c3e0696f9685b7f2d28bcbb2bd0c6088ca5dbe441679277d4c8e8833514",
            DIAGNOSTIC_STAGE,
        )
        self.assertIn("candidate_prefix_calls -eq 199", DIAGNOSTIC_RUNNER)
        self.assertIn("candidate_prefix_bytes -eq 1591136", DIAGNOSTIC_RUNNER)
        self.assertIn("hardware_package_created = $false", DIAGNOSTIC_RUNNER)

    def test_production_artifacts_are_identity_locked_and_diagnostics_stripped(self):
        self.assertIn(
            "2dce40667b08a94bcc265f5eacb85f848bcf397cc67bab228dd0609698d9102d",
            PRODUCTION_PACKAGE,
        )
        self.assertIn("OPENMW_PS3_WP1266_PRODUCTION_PACKAGE_OPD_SIZE=\"280fc8\"", PRODUCTION_PACKAGE)
        self.assertIn(
            "798651f54104c1b2df687f3c186aa67a7da18c81409e33b819d4f58f8ee63871",
            PRODUCTION_STAGE,
        )
        self.assertIn("direct_sysfs_shared_read = $true", PRODUCTION_STAGE)
        self.assertIn("diagnostics_stripped = $true", PRODUCTION_STAGE)
        self.assertIn("hardware_package_created = $false", PRODUCTION_STAGE)

    def test_production_runner_requires_policy_and_forbids_diagnostic_marker(self):
        self.assertIn("OPENMW_PS3_WP1266_PRODUCTION_RUN_REQUIRE_DIRECT_SYSFS", PRODUCTION_RUNNER)
        self.assertIn("stageResult.direct_sysfs_shared_read", BASE_RUNNER)
        self.assertIn("shared_bsa_seek_backend -eq 'sysFsLseek'", BASE_RUNNER)
        self.assertIn("shared_bsa_read_backend -eq 'sysFsRead'", BASE_RUNNER)
        self.assertIn("OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ", BASE_RUNNER)

    def test_report_accepts_replicated_gain_but_retains_physical_gate(self):
        measurement = REPORT["measurement"]
        correctness = REPORT["correctness"]
        self.assertEqual(
            REPORT["decision"], "accepted_production_candidate_pending_physical_ps3_gate"
        )
        self.assertEqual(measurement["candidate_prefix_calls_each_run"], [199, 199, 199])
        self.assertEqual(measurement["prefix_total_median_reduction_percent"], 27.89)
        self.assertEqual(measurement["header_stream_core_median_reduction_percent"], 12.9)
        self.assertTrue(correctness["optimization_accepted"])
        self.assertTrue(correctness["production_gate_passed"])
        self.assertTrue(REPORT["production_candidate_created"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertFalse(REPORT["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
