from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "input" / "wp500-native-gameplay-input-consumer.json"
ADR = ROOT / "docs" / "adr" / "0054-native-openmw-gameplay-input-consumer.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp500-native-gameplay-input-consumer.patch"
ADAPTER = ROOT / "platform" / "ps3" / "input" / "OpenMwInputAdapter.cpp"
RUNTIME = ROOT / "platform" / "ps3" / "input" / "Ps3OpenMwInputRuntime.cpp"
BINDING = ROOT / "platform" / "ps3" / "input" / "GameplayConfigurationBinding.hpp"
PREGAME = ROOT / "platform" / "ps3" / "frontend" / "Ps3PreGameRuntime.cpp"


class NativeGameplayInputConsumerEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.adapter = ADAPTER.read_text(encoding="utf-8")
        cls.runtime = RUNTIME.read_text(encoding="utf-8")
        cls.binding = BINDING.read_text(encoding="utf-8")
        cls.pregame = PREGAME.read_text(encoding="utf-8")

    def test_move_publication_requires_player_reference(self) -> None:
        contract = self.evidence["player_reference"]
        self.assertEqual(self.evidence["work_package"], "WP-500")
        self.assertTrue(contract["move_confirmation_requires_reference_pose"])
        self.assertTrue(contract["move_publication_requires_valid_calibration"])
        self.assertEqual(contract["savedata_record_bytes"], 16)
        self.assertTrue(contract["calibration_recaptured_each_boot"])
        self.assertIn("isValid(playerSpaceCalibration)", self.binding)
        self.assertIn("calibrationFromReferencePose", self.pregame)
        self.assertIn("PlayerReferenceRequired", self.pregame)

    def test_action_adapter_is_authoritative_only_for_move(self) -> None:
        consumer = self.evidence["production_consumer"]
        self.assertTrue(consumer["ds3_uses_standard_sdl_path"])
        self.assertTrue(consumer["move_channels_authoritative"])
        self.assertTrue(consumer["device_loss_neutralizes_move_channels"])
        self.assertTrue(consumer["no_frame_preserves_previous_sample"])
        for channel in (
            "GameMenu",
            "Activate",
            "Use",
            "Jump",
            "Sneak",
            "MoveForwardBackward",
            "MoveLeftRight",
            "LookUpDown",
            "LookLeftRight",
        ):
            self.assertIn(f"OpenMwActionChannel::{channel}", self.adapter)
        self.assertIn("result.authoritative.fill(true)", self.adapter)
        self.assertIn("InputProfile::DualShock3", self.adapter)
        self.assertIn("TrackingPipelineStatus::NoFrame", self.runtime)
        self.assertIn("releaseFrame", self.runtime)

    def test_production_mwinput_consumes_native_values(self) -> None:
        consumer = self.evidence["production_consumer"]
        self.assertTrue(consumer["input_manager_consumes_binding"])
        self.assertTrue(consumer["normal_openmw_action_readers_receive_values"])
        self.assertTrue(consumer["snap_turn_applied_to_player_yaw"])
        self.assertIn("mPs3InputRuntime->start(binding)", self.overlay)
        self.assertIn("setNativeActionValue", self.overlay)
        self.assertIn("return mNativeActionValues", self.overlay)
        self.assertIn("getWorld()->getPlayer().yaw", self.overlay)
        self.assertIn("OPENMW_PS3_GAMEPLAY_INPUT_CONSUMER_START", self.overlay)
        self.assertIn("Accepted for WP-500", self.adr)

    def test_host_cell_probe_and_rolling_gates_pass(self) -> None:
        host = self.evidence["host_gate"]
        cell = self.evidence["cell_gate"]
        probe = self.evidence["rpcs3_probe"]
        self.assertEqual(host["configured_tests_passed"], host["configured_tests"])
        self.assertEqual(host["renderer_evidence_tests_passed"], 99)
        self.assertTrue(cell["complete_openmw_target_linked"])
        self.assertTrue(cell["production_mwinput_compiled"])
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        self.assertEqual(probe["load_bytes"], 16)
        self.assertEqual(probe["save_bytes"], 16)
        self.assertTrue(probe["openmw_runtime_bound"])
        self.assertTrue(probe["player_space_reference_gate_satisfied"])
        for update in self.evidence["rolling_baselines"].values():
            self.assertEqual(update["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])

    def test_claim_boundary_excludes_unobserved_physical_integrations(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["production_input_manager_consumes_binding"])
        self.assertTrue(boundary["complete_shell_linked_and_packaged"])
        for key in (
            "complete_shell_openmw_main_observed",
            "production_input_marker_observed",
            "physical_move_reference_capture",
            "tracked_hands_rendered_in_openmw",
            "motion_attack_type_applied_to_mechanics",
            "motion_block_applied_to_mechanics",
            "arcdash_collision_adapter_integrated",
            "physical_controller_usability",
            "dual_move_plus_framepacked_30fps",
            "physical_console",
        ):
            self.assertFalse(boundary[key])


if __name__ == "__main__":
    unittest.main()
