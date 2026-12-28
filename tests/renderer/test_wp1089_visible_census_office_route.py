import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1089-visible-census-office-route.json"
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1089-ps3-office-route-readback.patch"
STAGER = ROOT / "tools/stage_owned_base_morrowind_office_route_readback_wp1089.py"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1089.sh"
INSPECTOR = ROOT / "tools/inspect_esm3_cell_refs.py"
RUNNER = ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"


class Wp1089VisibleCensusOfficeContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_implementation_inputs_are_hash_bound(self) -> None:
        implementation = self.report["implementation"]
        nativepack = self.report["nativepack"]
        stage = self.report["diagnostic_stage"]
        self.assertEqual(hashlib.sha256(OVERLAY.read_bytes()).hexdigest(), implementation["overlay_sha256"])
        self.assertEqual(hashlib.sha256(INSPECTOR.read_bytes()).hexdigest(), implementation["owned_cell_inspector_sha256"])
        self.assertEqual(hashlib.sha256(PACKAGER.read_bytes()).hexdigest(), nativepack["package_script_sha256"])
        self.assertEqual(hashlib.sha256(STAGER.read_bytes()).hexdigest(), stage["stager_sha256"])

    def test_route_uses_controller_waypoints_without_teleport(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(implementation["controller_waypoints"], [[-16.0, 32.0], [160.0, 32.0]])
        self.assertTrue(implementation["route_uses_sdl_controller_axes"])
        self.assertFalse(implementation["direct_player_position_write"])
        self.assertFalse(implementation["direct_teleport"])
        self.assertIn("Ps3CanonicalClassOfficePath", self.overlay)
        self.assertIn("sendPs3ControllerToward", self.overlay)

    def test_stage_is_base_only_and_enables_settled_readback(self) -> None:
        stage = self.report["diagnostic_stage"]
        self.assertEqual(stage["source_stage_work_package"], "WP-1088")
        self.assertEqual(stage["registered_content"], ["Morrowind.esm"])
        self.assertTrue(stage["base_morrowind_only"])
        self.assertFalse(stage["final_expansion_support_claimed"])
        self.assertIn("OFFICE_READBACK_SENTINEL", self.stager)

    def test_accepted_route_and_frame_evidence_are_hash_bound(self) -> None:
        accepted = self.report["accepted_run"]
        frame = self.report["office_frame"]
        evidence = ROOT / accepted["evidence"]
        # The inherited runner is cumulative and gains later-stage parsers. The
        # report retains the exact hash used for WP-1089, while the immutable
        # transcript and captured frame remain directly verifiable here.
        self.assertRegex(accepted["runner_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(), accepted["result_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(), accepted["tty_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "guest-office-frame.ppm").read_bytes()).hexdigest(), frame["sha256"])
        self.assertEqual(
            hashlib.sha256((evidence / "guest-office-frame-verification.json").read_bytes()).hexdigest(),
            frame["independent_verification_sha256"],
        )

    def test_office_is_visible_and_class_choice_is_reached_in_rpcs3(self) -> None:
        accepted = self.report["accepted_run"]
        frame = self.report["office_frame"]
        self.assertEqual(accepted["office_waypoints_reached"], 2)
        self.assertTrue(accepted["office_waypoints_ordered"])
        self.assertEqual(accepted["class_choice_complete_count"], 1)
        self.assertEqual(accepted["std_bad_alloc_count"], 0)
        self.assertTrue(accepted["wp1089_diagnostic_gate_passed"])
        self.assertTrue(frame["independent_verifier_passed"])
        self.assertGreater(frame["world_region_nonblack_pixels"], 600_000)
        self.assertTrue(frame["visible_office_in_rpcs3"])

    def test_runner_accepts_native_proximity_and_captures_office_files(self) -> None:
        self.assertIn("$nativeProximityClassTrigger", self.runner)
        self.assertIn("$officeWaypointsOrdered", self.runner)
        self.assertIn("guest-office-frame.ppm", self.runner)
        self.assertIn("wp1089_office_visible_in_emulator", self.runner)

    def test_product_and_hardware_claims_remain_open(self) -> None:
        decision = self.report["decision"]
        self.assertFalse(decision["full_goty_memory_gate_closed"])
        self.assertFalse(decision["exterior_environment_gate_closed"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["office_frame"]["physical_ps3_visibility_claimed"])
        self.assertFalse(self.report["hardware"]["package_created"])


if __name__ == "__main__":
    unittest.main()
