from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays/openmw-0.51.0/wp1055-ps3-canonical-race-traversal.patch"
)


class CanonicalRaceTraversalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")

    def test_diagnostic_is_fixed_and_opt_in(self) -> None:
        self.assertIn(
            "/app_home/openmw/wp1055-canonical-race-traversal.enabled",
            self.overlay,
        )
        self.assertIn("ps3CanonicalRaceTraversalDiagnosticRequested", self.overlay)
        self.assertIn("physical_payload=0", self.overlay)

    def test_uses_the_vanilla_prison_ship_route(self) -> None:
        for token in (
            '"Imperial Prison Ship"',
            '"chargen_shipdoor"',
            '"chargen boat guard 2"',
            "Ps3CanonicalRaceStairsX = 195.0F",
            "Ps3CanonicalRaceStairsY = 100.0F",
            "Ps3CanonicalRaceDockScriptGoalX = -8914.0F",
            "Ps3CanonicalRaceDockScriptGoalY = -73093.0F",
            'Ps3CanonicalRaceDockGuardRef\n+            = "chargen dock guard"',
        ):
            self.assertIn(token, self.overlay)

    def test_uses_the_authored_pathgrid_while_tracing_the_escort_guard(self) -> None:
        self.assertIn("world->searchPtr(", self.overlay)
        self.assertIn("Ps3CanonicalRaceGuideRef", self.overlay)
        self.assertIn("guide.getRefData().getPosition().asVec3()", self.overlay)
        self.assertIn("guide=%u guide_x=%.6f guide_y=%.6f guide_z=%.6f", self.overlay)
        self.assertIn("Ps3CanonicalRaceCabinPath", self.overlay)
        self.assertIn("stage=pathgrid_waypoint_reached", self.overlay)
        for point in (
            "{ 89.0F, -105.0F }",
            "{ 9.0F, 1286.0F }",
            "{ 7.0F, 1470.0F }",
            "{ 215.0F, -42.0F }",
        ):
            self.assertIn(point, self.overlay)

    def test_guide_lookup_and_update_rate_telemetry_are_throttled(self) -> None:
        self.assertEqual(self.overlay.count("world->searchPtr("), 2)
        progress_gate = self.overlay.index(
            "mPs3CanonicalRaceTraversalProgressElapsed"
            "\n+            >= Ps3CanonicalRaceProgressSeconds"
        )
        guide_lookup = self.overlay.index("world->searchPtr(")
        self.assertGreater(guide_lookup, progress_gate)
        self.assertIn("mPs3CanonicalRaceTraversalProgressFrames", self.overlay)
        self.assertIn("updates=%u sim_fps=%.3f", self.overlay)

    def test_routes_only_through_controller_events(self) -> None:
        self.assertIn("SDL_CONTROLLER_AXIS_LEFTX", self.overlay)
        self.assertIn("SDL_CONTROLLER_AXIS_LEFTY", self.overlay)
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTY", self.overlay)
        self.assertIn("SDL_CONTROLLER_BUTTON_A", self.overlay)
        self.assertIn("controllerManager.buttonPressed", self.overlay)
        self.assertIn("controllerManager.buttonReleased", self.overlay)
        self.assertNotIn("PositionCell", self.overlay)
        self.assertNotIn("setPlayerPosition", self.overlay)
        self.assertNotIn("teleportPlayer", self.overlay)

    def test_starts_only_after_the_committed_diagnostic_name(self) -> None:
        self.assertIn(
            'player.get<ESM::NPC>()->mBase->mName == "Nerevar"',
            self.overlay,
        )
        self.assertNotIn(
            "else if (mPs3CanonicalRaceNameModeObserved)", self.overlay
        )

    def test_stops_at_race_selection_without_selecting_a_race(self) -> None:
        self.assertIn("containsMode(MWGui::GM_Race)", self.overlay)
        self.assertIn("stage=race_dialog_visible", self.overlay)
        self.assertNotIn("selectRace(", self.overlay)

    def test_hatch_aim_converges_instead_of_spinning(self) -> None:
        self.assertIn("desiredYaw = std::atan2", self.overlay)
        self.assertIn("yawDelta", self.overlay)
        self.assertIn("std::fabs(yawDelta) > 0.04", self.overlay)
        self.assertIn("pitchScanPhase", self.overlay)
        self.assertNotIn("SDL_CONTROLLER_AXIS_RIGHTX, -20000", self.overlay)

    def test_dock_trigger_converges_and_holds_instead_of_spinning(self) -> None:
        self.assertIn("Ps3CanonicalRaceDockHoldDistance = 80.0F", self.overlay)
        self.assertIn("Ps3CanonicalRaceDockSlowdownDistance = 160.0F", self.overlay)
        self.assertIn("Ps3CanonicalRaceDockRawMagnitude = 8000.0", self.overlay)
        self.assertIn("Ps3CanonicalRaceDockGuardRefreshSeconds = 0.5F", self.overlay)
        self.assertIn("stage=dock_guard_acquired", self.overlay)
        self.assertIn("stage=dock_trigger_hold", self.overlay)
        self.assertIn(
            "neutralizePs3CanonicalTraversalAxes(*mControllerManager)",
            self.overlay,
        )
        self.assertIn("stage=dock_trigger reason=%s", self.overlay)
        self.assertIn(
            "dockDistance > Ps3CanonicalRaceDockSlowdownDistance",
            self.overlay,
        )
        self.assertIn("mPs3CanonicalRaceDockGuardX", self.overlay)
        self.assertIn("mPs3CanonicalRaceDockGuardY", self.overlay)

    def test_hatch_camera_axes_are_both_neutralized(self) -> None:
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTX, 0", self.overlay)
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTY, 0", self.overlay)

    def test_failure_telemetry_localizes_the_route(self) -> None:
        for token in (
            "OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE",
            "cell_type=%s cell=%.*s",
            "x=%.6f y=%.6f z=%.6f yaw=%.6f pitch=%.6f",
            "controls=%u gui=%u mode=%d modal=%u focus=%s",
            "stage=hatch_focus reason=timeout",
            "stage=dock_approach reason=%s",
            "stage=dock_trigger reason=%s",
        ):
            self.assertIn(token, self.overlay)

    def test_claim_boundary_is_explicit(self) -> None:
        self.assertIn("ordinary_controller_route=1", self.overlay)
        self.assertIn("direct_position_write=0", self.overlay)
        self.assertIn("direct_teleport=0", self.overlay)
        self.assertIn("console=0", self.overlay)


if __name__ == "__main__":
    unittest.main()
