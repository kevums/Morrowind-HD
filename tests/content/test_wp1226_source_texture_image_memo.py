import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1226-ps3-source-texture-image-memo.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-source-texture-image-memo-wp1226.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-source-texture-image-memo-nativepack-wp1226.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-source-texture-image-memo-rpcs3-wp1226.ps1").read_text(encoding="utf-8")
RUN = (ROOT / "scripts/run-source-texture-image-memo-rpcs3-wp1226.ps1").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1226-source-texture-image-memo.json").read_text(encoding="utf-8"))


class SourceTextureImageMemoTests(unittest.TestCase):
    def test_memo_is_ps3_only_scoped_and_identity_preserving(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("mPs3SourceTextureImages", PATCH)
        self.assertIn("cached.first == st", PATCH)
        self.assertIn("return cached.second", PATCH)
        self.assertIn("mPs3SourceTextureImages.emplace_back(st, image)", PATCH)

    def test_candidate_reports_complete_memo_accounting(self):
        self.assertIn("OPENMW_PS3_WP1226_SOURCE_TEXTURE_MEMO schema=1", PATCH)
        for field in ("requests=%u", "hits=%u", "misses=%u", "entries=%u"):
            self.assertIn(field, PATCH)

    def test_owner_and_native_boundaries_remain_gated(self):
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)

    def test_runner_requires_accounting_same_config_and_lower_cost(self):
        self.assertIn("$matches.Count -eq 42", RUN)
        self.assertIn("$_.requests -ne ($_.hits + $_.misses)", RUN)
        self.assertIn("$_.entries -ne $_.misses", RUN)
        self.assertIn("$configMatched", RUN)
        self.assertIn("$candidateImage -lt [long]$control.aggregate_us.image", RUN)
        self.assertIn("$candidateTotal -lt $controlTotal", RUN)

    def test_candidate_rejection_and_source_revert_are_recorded(self):
        self.assertEqual(REPORT["status"], "rejected")
        self.assertFalse(REPORT["production_policy_promoted"])
        self.assertTrue(REPORT["source_overlay_reverted"])
        self.assertTrue(REPORT["passed_correctness"])
        self.assertFalse(REPORT["passed_performance"])
        self.assertEqual(REPORT["delta_percent"]["image_requests_reduction"], 51.63)
        self.assertLess(REPORT["delta_percent"]["image_time_reduction"], 0)


if __name__ == "__main__":
    unittest.main()
