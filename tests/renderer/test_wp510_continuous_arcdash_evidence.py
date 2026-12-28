from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "input" / "wp510-continuous-openmw-arcdash-bridge.json"
ADR = ROOT / "docs" / "adr" / "0056-continuous-openmw-arcdash-bridge.md"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp510-continuous-arcdash-integration.patch"
RUNTIME_SOURCE = ROOT / "platform" / "ps3" / "input" / "OpenMwArcDashRuntime.cpp"
MOVEMENT_SOURCE = ROOT / "platform" / "ps3" / "input" / "OpenMwArcDashMovement.cpp"
RUNTIME_RESULT = ROOT / "reports" / "runtime" / "wp510-arcdash-rpcs3-certified" / "result.json"
LLVM_RESULT = ROOT / "reports" / "runtime" / "wp510-arcdash-rpcs3-final-precompile-oom" / "result.json"


class ContinuousArcDashEvidenceTest(unittest.TestCase):
    def test_wp510_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        adr = ADR.read_text(encoding="utf-8")
        overlay = OVERLAY.read_text(encoding="utf-8")
        source = RUNTIME_SOURCE.read_text(encoding="utf-8")
        movement = MOVEMENT_SOURCE.read_text(encoding="utf-8")
        runtime = json.loads(RUNTIME_RESULT.read_text(encoding="utf-8"))
        llvm = json.loads(LLVM_RESULT.read_text(encoding="utf-8"))

        self.assertEqual(evidence["work_package"], "WP-510")
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            evidence["overlay"]["integration_sha256"],
        )
        self.assertTrue(evidence["overlay"]["reverse_apply_from_wp510_check"])

        bridge = evidence["runtime_bridge"]
        gates = evidence["movement_gates"]
        self.assertTrue(bridge["dual_move_only"])
        self.assertEqual(bridge["maximum_stale_sideband_seconds"], 0.1)
        self.assertTrue(bridge["update_after_mechanics_before_physics"])
        self.assertTrue(gates["worldspace_change_cancels"])
        self.assertTrue(gates["seamless_exterior_grid_change_ignored"])
        self.assertIn("updateOpenMwArcDash(frametime, paused)", overlay)
        self.assertIn("MaximumStaleSidebandSeconds = 0.10F", source)

        bullet = evidence["bullet_adapter"]
        detour = evidence["detour_adapter"]
        self.assertEqual(bullet["full_player_shape_sweep"], "castActorShape")
        self.assertEqual(bullet["shape_clearance"], "isActorShapeClear")
        self.assertEqual(detour["include_flags"], ["walk", "swim"])
        self.assertEqual(detour["fixed_polygon_capacity"], 32)
        self.assertEqual(detour["fixed_corner_capacity"], 32)
        self.assertTrue(detour["destination_polygon_required"])
        self.assertTrue(detour["straight_path_end_flag_required"])
        self.assertFalse(detour["dynamic_path_buffers"])
        for token in (
            "castActorShape",
            "isActorShapeClear",
            "findNearestPoly",
            "findPath",
            "findStraightPath",
            "DT_STRAIGHTPATH_END",
            "Flag_walk",
            "Flag_swim",
        ):
            self.assertIn(token, source)

        ordinary = evidence["ordinary_movement"]
        self.assertEqual(ordinary["api"], "MWBase::World::queueMovement")
        self.assertTrue(ordinary["dry_land_vertical_request_zeroed"])
        self.assertEqual(ordinary["teleport_calls"], 0)
        self.assertEqual(ordinary["absolute_position_calls"], 0)
        self.assertIn("world.queueMovement", source)
        self.assertIn("worldVelocity.z = 0.0F", source)
        self.assertIn("std::cos(actorYawRadians)", movement)
        for forbidden in ("teleport", "fadeOut", "fadeIn", "moveObject", "setPosition"):
            self.assertNotIn(forbidden, source)

        preview = evidence["preview_and_telemetry"]
        self.assertTrue(preview["continuous_preview"])
        self.assertTrue(preview["dotted_ballistic_arc"])
        self.assertIn("drawer.drawCube", source)
        self.assertIn("OPENMW_PS3_ARCDASH_START", source)
        self.assertIn("OPENMW_PS3_ARCDASH_FRAME", source)

        host = evidence["host_gate"]
        cell = evidence["cell_gate"]
        package = evidence["rolling_package"]
        self.assertEqual(host["current_wsl_configured_tests_passed"], 17)
        self.assertEqual(host["renderer_evidence_tests_passed"], 105)
        self.assertTrue(cell["complete_openmw_target_linked"])
        self.assertLess(cell["loadable_text_bytes"], cell["v070_comparison_text_bytes"])
        self.assertFalse(cell["linker_contract_relaxed"])
        self.assertEqual(package["payload_files"], ["PARAM.SFO", "USRDIR/EBOOT.BIN"])
        self.assertEqual(package["eboot"]["sha256"], runtime["eboot_sha256"])

        emulator = evidence["rpcs3_game_shell"]
        self.assertEqual(runtime["ppu_decoder"], "Interpreter (static)")
        self.assertTrue(runtime["loader_boundary_observed"])
        self.assertFalse(runtime["marker_observed"])
        self.assertFalse(runtime["timed_out"])
        self.assertEqual(runtime["fatal_lines"], 0)
        self.assertTrue(runtime["config_unchanged"])
        self.assertEqual(emulator["loader_boundary_seconds"], 11.711449)
        self.assertTrue(llvm["fatal_lines"] > 0)
        self.assertFalse(llvm["loader_boundary_observed"])
        self.assertTrue(evidence["rpcs3_llvm_diagnostic"]["jit_out_of_memory"])

        boundary = evidence["evidence_boundary"]
        self.assertTrue(boundary["production_bullet_adapter_linked"])
        self.assertTrue(boundary["production_detour_adapter_linked"])
        self.assertTrue(boundary["portable_controller_and_movement_executed"])
        for key in (
            "complete_shell_openmw_main_observed",
            "production_marker_observed",
            "live_arcdash_observed_in_openmw",
            "live_bullet_sweep_observed",
            "live_detour_path_observed",
            "live_queue_movement_observed",
            "physical_controller_usability",
            "dual_move_aim_and_commit",
            "dual_move_plus_framepacked_30fps",
            "physical_console",
        ):
            self.assertFalse(boundary[key])
        self.assertIn("never become a teleport", adr)
        self.assertIn("Physical PS3 testing remains required", adr)


if __name__ == "__main__":
    unittest.main()
