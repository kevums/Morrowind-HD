import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp886-compact-quaternion-keys.json"


class Wp886CompactQuaternionKeysEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_candidate_progression_preserves_base_gate_and_ends_in_success(self) -> None:
        candidates = self.report["candidate_runs"]
        self.assertEqual(len(candidates), 8)
        self.assertTrue(all(candidate["base_gate_passed"] for candidate in candidates))
        self.assertTrue(all(not candidate["third_person_gate_passed"] for candidate in candidates[:-1]))
        self.assertTrue(candidates[-1]["third_person_gate_passed"])
        self.assertEqual(candidates[-1]["bad_alloc_lines"], 0)

    def test_root_cause_and_fix_sizes_are_exact(self) -> None:
        cause = self.report["root_cause"]
        fix = self.report["fix"]
        self.assertEqual(cause["failed_map_count"], 1529)
        self.assertEqual(cause["old_element_bytes"], 104)
        self.assertEqual(fix["new_element_bytes"], 40)
        self.assertEqual(fix["bytes_removed_per_rotation_key"], 64)
        self.assertIn("__PSL1GHT__", fix["scope"])

    def test_memory_headroom_and_parse_completion_are_recorded(self) -> None:
        memory = self.report["memory_comparison"]
        self.assertEqual(memory["v164_record_92_reserve_before_bytes"], 172032)
        self.assertGreater(memory["v165_record_92_reserve_before_bytes"], 11_000_000)
        self.assertGreater(memory["v165_parse_complete_bytes"], 9_000_000)
        self.assertGreater(memory["v165_rebuild_complete_bytes"], 9_000_000)

    def test_successful_package_and_stage_are_hash_pinned(self) -> None:
        latest = self.report["candidate_runs"][-1]
        stage = self.report["current_diagnostic_stage"]
        expected = "5aa5e223d288d58b77ea9529475f59e577c0332ede8a2e240af5dca2f2de9087"
        self.assertEqual(latest["eboot_sha256"], expected)
        self.assertEqual(stage["eboot_sha256"], expected)
        self.assertFalse(stage["distributable"])
        self.assertTrue(stage["rpcs3_only"])

    def test_hardware_is_deferred_and_renderer_was_restored(self) -> None:
        self.assertFalse(self.report["scope"]["hardware_test_requested"])
        self.assertFalse(self.report["verification"]["hardware_test_needed"])
        self.assertEqual(self.report["host_test_control"]["rpcs3_renderer_restored_to"], "Vulkan")


if __name__ == "__main__":
    unittest.main()
