import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp887-lean-compact-quaternion-keys.json"


class Wp887LeanCompactQuaternionKeysEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_deep_telemetry_is_opt_in_but_functional_scope_remains(self) -> None:
        implementation = self.report["implementation"]
        self.assertFalse(implementation["diagnostic_macro_enabled"])
        self.assertEqual(len(implementation["gated_helpers"]), 5)
        self.assertTrue(implementation["view_change_scope_retained"])
        self.assertTrue(implementation["compact_quaternion_keys_retained"])

    def test_lean_runtime_passes_every_gate_without_deep_logs(self) -> None:
        runtime = self.report["runtime"]
        self.assertTrue(runtime["base_gate_passed"])
        self.assertTrue(runtime["native_world_present_gate_passed"])
        self.assertTrue(runtime["native_world_readback_gate_passed"])
        self.assertTrue(runtime["owned_goty_gate_passed"])
        self.assertTrue(runtime["third_person_gate_passed"])
        self.assertEqual(runtime["third_person_bad_alloc_lines"], 0)
        self.assertEqual(runtime["deep_telemetry_lines"], 0)

    def test_package_and_owner_stage_pin_the_same_eboot(self) -> None:
        package = self.report["package"]
        stage = self.report["owner_stage"]
        expected = "5ed9435b61adafc1e67785b9e49b1e3cced1ed2a4f872ca16f03c2dbca251686"
        self.assertEqual(package["eboot_sha256"], expected)
        self.assertEqual(stage["eboot_sha256"], expected)
        self.assertTrue(package["distributable"])
        self.assertFalse(stage["distributable"])

    def test_lean_candidate_reduces_binary_and_log_size(self) -> None:
        package = self.report["package"]
        comparison = self.report["diagnostic_comparison"]
        self.assertGreater(package["eboot_bytes_removed_vs_v165"], 3000)
        self.assertGreater(comparison["tty_bytes_removed"], 1_000_000)
        self.assertTrue(comparison["v165_third_person_gate_passed"])
        self.assertTrue(comparison["v166_third_person_gate_passed"])

    def test_hardware_is_deferred_and_host_state_is_restored(self) -> None:
        control = self.report["host_test_control"]
        self.assertTrue(control["windows_tes3mp_server_preserved"])
        self.assertEqual(control["rpcs3_renderer_restored_to"], "Vulkan")
        self.assertFalse(self.report["verification"]["hardware_test_needed"])


if __name__ == "__main__":
    unittest.main()
