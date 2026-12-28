import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
PATCH = (ROOT / "overlays/openmw-0.51.0/wp1223-ps3-share-state-after-redundant.patch").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build-openmw-share-state-after-redundant-wp1223.sh").read_text(encoding="utf-8")
PACKAGE = (ROOT / "scripts/package-openmw-share-state-after-redundant-nativepack-wp1223.sh").read_text(encoding="utf-8")
STAGE = (ROOT / "scripts/stage-share-state-after-redundant-rpcs3-wp1223.ps1").read_text(encoding="utf-8")
ADR = (ROOT / "docs/adr/0344-share-state-after-redundant-nodes-on-ps3.md").read_text(encoding="utf-8")
REPORT = json.loads((ROOT / "reports/renderer/wp1223-share-state-after-redundant.json").read_text(encoding="utf-8"))


class ShareStateAfterRedundantTests(unittest.TestCase):
    def test_reorder_is_ps3_distant_only(self):
        self.assertIn("#if defined(__PSL1GHT__)", PATCH)
        self.assertIn("setPs3ShareStateAfterRedundant(ps3DistantTrace)", PATCH)
        self.assertIn("OPENMW_PS3_WP1223_SHARE_STATE_ORDER schema=1", PATCH)

    def test_all_passes_remain_and_share_precedes_group_merge(self):
        self.assertIn("shareDuplicateState();", PATCH)
        self.assertIn("MergeGroupsVisitor mgrp(this);", PATCH)
        self.assertLess(PATCH.index("shareDuplicateState();\n+#if defined(__PSL1GHT__)"), PATCH.index("MergeGroupsVisitor mgrp(this);"))
        self.assertNotIn("-        _sharedStateManager->share(node)", PATCH)

    def test_defer_falls_back_when_redundant_pass_is_disabled(self):
        self.assertIn("&& (options & REMOVE_REDUNDANT_NODES)", PATCH)
        self.assertIn("&& !ps3DeferSharedState", PATCH)
        self.assertIn("image contains parked WP1183 diagnostics", BUILD)
        self.assertIn("verify_ps3_inline_savres.py", PACKAGE)
        self.assertIn("verify_ps3_linked_elf_import_table.py", PACKAGE)
        self.assertIn("hardware_package_created = $false", STAGE)
        self.assertIn("candidate_set_changed = $false", STAGE)

    def test_measured_candidate_is_promoted(self):
        self.assertIn("Accepted as the rolling PS3 source baseline.", ADR)
        self.assertEqual(REPORT["status"], "accepted_source_baseline")
        self.assertTrue(REPORT["production_policy_promoted"])
        self.assertEqual(REPORT["optimizer_us"]["baseline"], 122156)
        self.assertEqual(REPORT["optimizer_us"]["candidate"], 95337)
        self.assertEqual(REPORT["program_cache_accounting"]["requests"], 184)
        self.assertEqual(REPORT["program_cache_accounting"]["hits"], 143)
        self.assertEqual(REPORT["coverage"]["distant_instances"], 108)
        self.assertEqual(REPORT["coverage"]["fatal_lines"], 0)


if __name__ == "__main__":
    unittest.main()
