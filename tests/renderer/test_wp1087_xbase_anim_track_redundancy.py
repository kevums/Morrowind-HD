import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/keyframe_content_analyzer/main.cpp"
CMAKE = ROOT / "tools/keyframe_content_analyzer/CMakeLists.txt"
BUILD = ROOT / "scripts/build-keyframe-content-analyzer.sh"
LOCK = ROOT / "config/nif-content-tool-lock.json"
REPORT = ROOT / "reports/renderer/wp1087-xbase-anim-track-redundancy.json"


class Wp1087KeyframeContentContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.cmake = CMAKE.read_text(encoding="utf-8")
        cls.build = BUILD.read_text(encoding="utf-8")
        cls.lock = json.loads(LOCK.read_text(encoding="utf-8"))
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_analyzer_and_build_are_hash_bound(self) -> None:
        analyzer = self.report["analyzer"]
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(), analyzer["source_sha256"])
        self.assertEqual(hashlib.sha256(BUILD.read_bytes()).hexdigest(), analyzer["build_script_sha256"])
        self.assertEqual(self.lock["nifly"]["commit"], analyzer["nifly_commit"])
        self.assertEqual(analyzer["output_sha256"], analyzer["repeat_output_sha256"])
        self.assertTrue(analyzer["deterministic_repeat"])

    def test_build_rejects_unpinned_or_dirty_nifly(self) -> None:
        self.assertIn("nifly commit mismatch", self.build)
        self.assertIn("nifly checkout is dirty", self.build)
        self.assertIn("-Werror", self.cmake)

    def test_analyzer_uses_exact_float_bits_and_aggregate_output(self) -> None:
        self.assertIn("std::memcpy(&result, &value", self.source)
        self.assertIn("std::set<std::uint32_t> uniqueTimes", self.source)
        self.assertIn("global_time_dictionary", self.source)
        self.assertNotIn("source_path", self.source)
        self.assertTrue(self.report["analyzer"]["aggregate_only_output"])

    def test_remaining_payload_is_predominantly_unique(self) -> None:
        measured = self.report["measurement"]
        self.assertEqual(measured["tracks"], 69)
        self.assertEqual(measured["keys"], 138899)
        self.assertEqual(measured["wp1086_compact_bytes"], 2655012)
        self.assertEqual(measured["all_identical_linear_or_constant"]["tracks"], 0)
        self.assertEqual(measured["exact_duplicate_tracks"]["groups"], 0)
        self.assertEqual(measured["by_kind"]["quaternion"]["keys"], 106597)
        self.assertEqual(
            measured["global_value_dictionaries"]["quaternion"]["savings_bytes"], 0
        )

    def test_small_dictionary_branch_is_deferred(self) -> None:
        measured = self.report["measurement"]
        decision = self.report["decision"]
        self.assertEqual(measured["global_time_dictionary"]["savings_bytes"], 256682)
        self.assertEqual(measured["combined_time_and_value_dictionary_savings_bytes"], 278780)
        self.assertFalse(decision["global_time_dictionary_implemented_now"])
        self.assertTrue(decision["source_binary32_precision_preserved"])
        self.assertTrue(decision["inspect_next_larger_runtime_allocation"])

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["decision"]["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])
        self.assertFalse(self.report["hardware"]["package_created"])


if __name__ == "__main__":
    unittest.main()
