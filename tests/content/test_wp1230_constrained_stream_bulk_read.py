import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1230-ps3-constrained-stream-bulk-read.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-constrained-stream-bulk-read-wp1230.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-constrained-stream-bulk-read-nativepack-wp1230.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-constrained-stream-bulk-read-rpcs3-wp1230.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-constrained-stream-bulk-read-rpcs3-wp1230.ps1").read_text(encoding="utf-8")
REPORT = (ROOT / "reports/renderer/wp1230-constrained-stream-bulk-read.json").read_text(encoding="utf-8")


class ConstrainedStreamBulkReadTests(unittest.TestCase):
    def test_fast_path_is_ps3_only_and_preserves_small_read_buffering(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("ConstrainedFileStreamBuf::xsgetn", PATCH)
        self.assertIn("requested < static_cast<std::streamsize>(sizeof(mBuffer))", PATCH)
        self.assertIn("underflow()", PATCH)

    def test_fast_path_preserves_range_and_short_read_semantics(self):
        self.assertIn("rangeRemaining", PATCH)
        self.assertIn("std::min(rangeRemaining, static_cast<std::size_t>(requested))", PATCH)
        self.assertIn("if (got == 0)", PATCH)
        self.assertIn("return copied", PATCH)

    def test_seek_and_underflow_share_tracked_native_position(self):
        self.assertIn("mFilePosition += got", PATCH)
        self.assertIn("mFilePosition - mOrigin - buffered", PATCH)
        self.assertIn("mFilePosition = mOrigin + newPos", PATCH)
        self.assertIn("mFilePosition = mOrigin + static_cast<std::size_t>(pos)", PATCH)

    def test_candidate_uses_wp1228_control_and_excludes_retired_probes(self):
        self.assertIn("apply-openmw-image-load-phase-timing-wp1228.sh", BUILD)
        self.assertIn("retired WP1229 probe", BUILD)
        self.assertIn("49c52c56ccb5fdd770839da92794efecd5e2dc363f9935e5d0fe3e86ce33a62a", PACKAGE)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)

    def test_rpc3_gate_requires_correctness_and_improvement_over_both_controls(self):
        self.assertIn("WP-1230-CONSTRAINED-STREAM-BULK-READ-CANDIDATE", STAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("$bestControlDecodeUs = [long]31121", RUN)
        self.assertIn("$bestControlImageManagerUs = [long]58375", RUN)
        self.assertIn("$bestControlResourceChainUs = [long]276247", RUN)
        self.assertIn("$correctnessGate -and $performanceGate", RUN)

    def test_promotion_uses_repeated_median_and_keeps_quality_policy(self):
        self.assertIn('"candidate_runs": [', REPORT)
        self.assertEqual(REPORT.count('"correctness_passed": true'), 3)
        self.assertIn('"decode": 28.23', REPORT)
        self.assertIn('"nif_plus_image": 7.30', REPORT)
        self.assertIn('"resource_chain": 0.68', REPORT)
        self.assertIn('"visual_policy_changed": false', REPORT)


if __name__ == "__main__":
    unittest.main()
