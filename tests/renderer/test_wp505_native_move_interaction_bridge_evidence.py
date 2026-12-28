from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "input" / "wp505-native-move-interaction-bridge.json"
ADR = ROOT / "docs" / "adr" / "0055-native-move-hand-and-combat-bridge.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp505-native-move-interaction-bridge.patch"
SIDEBAND = ROOT / "platform" / "ps3" / "input" / "GameplaySidebandBinding.cpp"
HAND = ROOT / "platform" / "ps3" / "input" / "OpenMwHandPresentationTransform.cpp"
RUNTIME_RESULT = ROOT / "reports" / "runtime" / "wp505-move-interaction-rpcs3-certified" / "result.json"


class NativeMoveInteractionBridgeEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.sideband = SIDEBAND.read_text(encoding="utf-8")
        cls.hand = HAND.read_text(encoding="utf-8")
        cls.runtime = json.loads(RUNTIME_RESULT.read_text(encoding="utf-8"))

    def test_whole_frame_sideband_is_coherent_and_generation_bound(self) -> None:
        bridge = self.evidence["sideband_bridge"]
        self.assertEqual(self.evidence["work_package"], "WP-505")
        self.assertTrue(bridge["whole_action_frame_published"])
        self.assertTrue(bridge["configuration_generation_carried"])
        self.assertTrue(bridge["clear_replaces_complete_frame"])
        self.assertIn("sBinding.actions = actions", self.sideband)
        self.assertIn("configurationGeneration == 0", self.sideband)
        self.assertIn("sBinding = {}", self.sideband)
        self.assertIn("publishGameplaySideband", self.overlay)

    def test_tracked_hands_bridge_after_update_traversal(self) -> None:
        hand = self.evidence["tracked_hand_bridge"]
        self.assertTrue(hand["player_first_person_only"])
        self.assertEqual(hand["player_to_openmw_position"], ["x", "-z", "y"])
        self.assertTrue(hand["fixed_hand_rejected"])
        self.assertTrue(hand["applied_after_update_traversal_before_render"])
        self.assertIn("-pose.positionMetres.z * unitsPerMetre", self.hand)
        self.assertIn("HandPoseSource::TrackedPlayerSpace", self.hand)
        self.assertIn("npcAnimation->updatePs3TrackedHands()", self.overlay)
        self.assertIn("mSkeleton->updateBoneMatrices(0)", self.overlay)

    def test_motion_combat_reuses_normal_openmw_mechanics(self) -> None:
        combat = self.evidence["motion_combat_bridge"]
        self.assertEqual(combat["attack_types"], ["chop", "slash", "thrust"])
        self.assertTrue(combat["normal_attack_animation_path_retained"])
        self.assertTrue(combat["normal_hit_and_damage_path_retained"])
        self.assertTrue(combat["move_block_requires_block_held"])
        self.assertTrue(combat["dualshock3_block_behavior_unchanged"])
        self.assertFalse(combat["direct_damage_path_added"])
        self.assertIn("ps3MotionAttackName", self.overlay)
        self.assertIn("calculateWindUp() const", self.overlay)
        self.assertIn("sideband.actions.blockHeld", self.overlay)

    def test_host_cell_package_and_exact_self_gates_pass(self) -> None:
        host = self.evidence["host_gate"]
        cell = self.evidence["cell_gate"]
        package = self.evidence["rolling_package"]
        emu = self.evidence["rpcs3_game_shell"]
        self.assertEqual(host["configured_tests_passed"], 20)
        self.assertEqual(host["renderer_evidence_tests_passed"], 104)
        self.assertTrue(cell["complete_openmw_target_linked"])
        self.assertTrue(cell["toc_overflow_resolved_by_out_of_line_sideband_storage"])
        self.assertFalse(cell["linker_contract_relaxed"])
        self.assertEqual(package["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(package["eboot"]["sha256"], self.runtime["eboot_sha256"])
        self.assertTrue(emu["exact_final_self_accepted"])
        self.assertTrue(self.runtime["loader_boundary_observed"])
        self.assertFalse(self.runtime["timed_out"])
        self.assertEqual(self.runtime["fatal_lines"], 0)
        self.assertTrue(self.runtime["config_unchanged"])

    def test_claim_boundary_excludes_unobserved_physical_behavior(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["production_sideband_linked"])
        self.assertTrue(boundary["production_hand_consumer_linked"])
        self.assertTrue(boundary["production_motion_mechanics_consumer_linked"])
        for key in (
            "complete_shell_openmw_main_observed",
            "production_marker_observed",
            "tracked_hands_rendered_in_openmw_observed",
            "motion_attack_applied_in_openmw_observed",
            "motion_block_applied_in_openmw_observed",
            "physical_hand_alignment_tuned",
            "arcdash_collision_adapter_integrated",
            "physical_controller_usability",
            "dual_move_plus_framepacked_30fps",
            "physical_console",
        ):
            self.assertFalse(boundary[key])
        self.assertIn("ArcDash", self.adr)
        self.assertIn("Physical PS3 validation", self.adr)
        self.assertIn("remains required", self.adr)


if __name__ == "__main__":
    unittest.main()
