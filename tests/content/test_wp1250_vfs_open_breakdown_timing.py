import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1250-ps3-vfs-open-breakdown-timing.patch").read_text()
BUILD = (ROOT / "scripts/build-openmw-vfs-open-breakdown-timing-wp1250.sh").read_text()
PACKAGE = (
    ROOT / "scripts/package-openmw-vfs-open-breakdown-timing-nativepack-wp1250.sh"
).read_text()
STAGE = (ROOT / "scripts/stage-vfs-open-breakdown-timing-rpcs3-wp1250.ps1").read_text()
RUN = (ROOT / "scripts/run-vfs-open-breakdown-timing-rpcs3-wp1250.ps1").read_text()
REPORT = json.loads((ROOT / "reports/renderer/wp1250-vfs-open-breakdown-timing.json").read_text())


class VfsOpenBreakdownTimingTests(unittest.TestCase):
    def test_probe_measures_stdio_open_and_seek_without_policy_changes(self):
        self.assertIn("Ps3IoTimingSnapshot", PATCH)
        self.assertIn("sPs3OpenUs", PATCH)
        self.assertIn("sPs3SeekUs", PATCH)
        self.assertIn("OPENMW_PS3_WP1250_VFS_OPEN_BREAKDOWN schema=1", PATCH)
        self.assertNotIn("viewing distance", PATCH.lower())
        self.assertNotIn("setWrap", PATCH)

    def test_probe_uses_thread_local_accounting(self):
        self.assertIn("thread_local std::uint64_t sPs3OpenUs", PATCH)
        self.assertIn("thread_local std::uint64_t sPs3SeekUs", PATCH)
        self.assertIn("ps3IoAfter.mOpenCount - ps3IoBefore.mOpenCount", PATCH)
        self.assertIn("ps3IoAfter.mSeekCount - ps3IoBefore.mSeekCount", PATCH)

    def test_build_layers_control_and_restores_probe(self):
        for marker in ("wp1228_applied", "wp1231_timing_applied", "wp1250_applied"):
            self.assertIn(marker, BUILD)
        self.assertIn("OPENMW_PS3_WP1239_TEXTURE_TYPE_CACHE", BUILD)
        self.assertIn("wp1250-ps3-vfs-open-breakdown-timing.patch", BUILD)

    def test_native_pack_is_identity_and_abi_pinned(self):
        self.assertIn("b547a027993841567a834b1ca3b427409a89729f07f301c7357671ec440b3982", PACKAGE)
        self.assertIn("280d10", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)

    def test_stage_and_runner_pin_signed_diagnostic(self):
        expected = "b69fd799903afabed1bbcba8c6d8cc5baf903b83196d3a1366b03de7edf374f1"
        self.assertIn(expected, STAGE)
        self.assertIn(expected, RUN)
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$sums.open_count_sum -eq 42", RUN)
        self.assertIn("$sums.seek_count_sum -eq 42", RUN)

    def test_report_selects_bounded_shared_handle_candidate(self):
        self.assertEqual(REPORT["decision"], "implement_bounded_shared_bsa_handle_candidate")
        self.assertEqual(REPORT["aggregate_microseconds"]["vfs_total"], 17588)
        self.assertEqual(REPORT["aggregate_microseconds"]["stdio_open"], 14763)
        self.assertAlmostEqual(REPORT["vfs_share_percent"]["stdio_open"], 83.94)
        self.assertEqual(REPORT["next_candidate"]["entry_limit_bytes"], 524288)

    def test_report_preserves_correctness_and_evidence_boundaries(self):
        self.assertTrue(REPORT["correctness"]["passed"])
        self.assertFalse(REPORT["timing_overlay_retained_in_active_source"])
        self.assertFalse(REPORT["production_baseline_changed"])
        self.assertFalse(REPORT["hardware_package_created"])
        self.assertIn("do not establish physical-PS3 storage latency", REPORT["measurement_boundary"])
        self.assertIn("WP1248 v2.27", REPORT["pending_hardware_gate"])


if __name__ == "__main__":
    unittest.main()
