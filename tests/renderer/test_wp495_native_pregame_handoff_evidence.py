from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "input" / "wp495-native-pregame-handoff.json"
ADR = ROOT / "docs" / "adr" / "0053-native-pregame-openmw-handoff.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp495-native-pregame-handoff.patch"
RUNTIME = ROOT / "platform" / "ps3" / "frontend" / "Ps3PreGameRuntime.cpp"
PROBE = ROOT / "platform" / "ps3" / "frontend" / "pregame_probe_main.cpp"
BINDING = ROOT / "platform" / "ps3" / "input" / "GameplayConfigurationBinding.hpp"
GAME_SHELL = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
RUNNER = ROOT / "scripts" / "run-probe-rpcs3.ps1"


class NativePreGameHandoffEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.runtime = RUNTIME.read_text(encoding="utf-8")
        cls.probe = PROBE.read_text(encoding="utf-8")
        cls.binding = BINDING.read_text(encoding="utf-8")
        cls.game_shell = GAME_SHELL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_shared_runtime_precedes_production_rsx_ownership(self) -> None:
        contract = self.evidence["production_handoff"]
        self.assertEqual(self.evidence["work_package"], "WP-495")
        self.assertTrue(contract["probe_and_openmw_use_same_runtime"])
        self.assertTrue(contract["invoked_before_openmw_rsx_device_initialize"])
        self.assertLess(
            self.game_shell.index("Frontend::runNativePreGame()"),
            self.game_shell.index("runtime.device.initialize()"),
        )
        self.assertIn("runNativePreGame()", self.probe)
        self.assertIn("Ps3PreGameRuntime.cpp", self.overlay)
        for library in ("camera", "gem", "spurs", "sysmodule"):
            self.assertIn(f"            {library}\n", self.overlay)

    def test_transaction_and_binding_fail_closed(self) -> None:
        contract = self.evidence["production_handoff"]
        self.assertEqual(contract["exact_savedata_record_bytes"], 16)
        self.assertTrue(contract["publication_requires_exact_save"])
        self.assertTrue(contract["publication_requires_rendered_confirmation"])
        self.assertTrue(contract["second_publication_rejected"])
        self.assertIn("result.save.transferredBytes", self.runtime)
        self.assertIn("PreGameSelectionRecordSize", self.runtime)
        self.assertIn("binding.ready || !isValid(configuration)", self.binding)
        self.assertIn("Input::clearGameplayConfiguration()", self.game_shell)

    def test_host_cell_and_exact_probe_gates_pass(self) -> None:
        host = self.evidence["host_gate"]
        cell = self.evidence["cell_gate"]
        probe = self.evidence["rpcs3_probe"]
        self.assertEqual(host["configured_tests_passed"], host["configured_tests"])
        self.assertEqual(host["renderer_evidence_tests_passed"], 94)
        self.assertTrue(cell["complete_openmw_target_linked"])
        self.assertEqual(probe["probe_schema"], 2)
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        self.assertEqual(probe["load_bytes"], 16)
        self.assertEqual(probe["save_bytes"], 16)
        self.assertTrue(probe["openmw_runtime_bound"])
        self.assertEqual(probe["binding_generation"], 1)
        self.assertIn("openmw_runtime_bound=1", self.runner)
        self.assertIn("binding_generation=1", self.runner)

    def test_rolling_and_loader_evidence_are_exact(self) -> None:
        for update in self.evidence["rolling_baselines"].values():
            self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        shell = self.evidence["rpcs3_game_shell"]
        self.assertTrue(shell["exact_final_self_accepted"])
        self.assertEqual(shell["fatal_lines"], 0)
        self.assertTrue(shell["config_unchanged"])
        self.assertIn("_sysProcessElf", shell["repeatable_loader_boundary"])
        self.assertIn("Accepted for WP-495", self.adr)

    def test_claim_boundary_does_not_imply_gameplay_consumption(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["production_boot_contract_linked"])
        self.assertTrue(boundary["shared_native_runtime_executed_in_packaged_probe"])
        self.assertTrue(boundary["immutable_configuration_published_to_openmw_process"])
        for key in (
            "complete_shell_openmw_main_observed",
            "production_menu_observed_inside_complete_shell",
            "openmw_gameplay_input_manager_consumes_binding",
            "physical_ds3_or_move_usability",
            "dual_move_plus_framepacked_30fps",
            "physical_console",
        ):
            self.assertFalse(boundary[key])


if __name__ == "__main__":
    unittest.main()
