import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1090-visible-census-office-exterior.json"
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1090-ps3-populated-exterior-readback.patch"
STAGER = ROOT / "tools/stage_owned_base_morrowind_populated_exterior_wp1090.py"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1090.sh"
INSPECTOR = ROOT / "tools/inspect_esm3_exterior_refs.py"
RUNNER = ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"


class Wp1090VisibleCensusOfficeExteriorContract(unittest.TestCase):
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
        self.assertEqual(hashlib.sha256(INSPECTOR.read_bytes()).hexdigest(), implementation["owned_exterior_inspector_sha256"])
        self.assertEqual(hashlib.sha256(PACKAGER.read_bytes()).hexdigest(), nativepack["package_script_sha256"])
        self.assertEqual(hashlib.sha256(STAGER.read_bytes()).hexdigest(), stage["stager_sha256"])

    def test_stage_is_base_only_and_enables_populated_exterior(self) -> None:
        stage = self.report["diagnostic_stage"]
        self.assertEqual(stage["source_stage_work_package"], "WP-1089")
        self.assertEqual(stage["registered_content"], ["Morrowind.esm"])
        self.assertEqual(stage["registered_archives"], ["Morrowind.bsa"])
        self.assertTrue(stage["base_morrowind_only"])
        self.assertFalse(stage["final_expansion_support_claimed"])
        self.assertIn("POPULATED_EXTERIOR_SENTINEL", self.stager)
        self.assertIn("wp1090-populated-exterior.enabled", self.stager)

    def test_initial_collision_cap_is_preserved_and_visible_scenery_is_batched(self) -> None:
        implementation = self.report["implementation"]
        self.assertTrue(implementation["initial_collision_safe_resident_cap_unchanged"])
        self.assertEqual(implementation["post_chargen_activation_budget"], 8)
        self.assertEqual(implementation["activation_radius"], 2048.0)
        self.assertEqual(implementation["memory_floor_bytes"], 8 * 1024 * 1024)
        self.assertIn("const unsigned int activationBudget = populatedExterior", self.overlay)
        self.assertIn("visibleScenery", self.overlay)
        for record_type in ("REC_STAT4", "REC_DOOR4", "REC_CONT4", "REC_LIGH4"):
            self.assertIn(record_type, self.overlay)

    def test_route_has_no_diagnostic_shortcut(self) -> None:
        implementation = self.report["implementation"]
        self.assertTrue(implementation["route_uses_sdl_controller_axes_and_buttons"])
        self.assertFalse(implementation["direct_player_position_write"])
        self.assertFalse(implementation["direct_teleport"])
        self.assertFalse(implementation["direct_gui_callback"])
        self.assertFalse(implementation["engine_console_used"])
        self.assertIn("focus=chargen customs door", self.runner)

    def test_accepted_runtime_and_frame_are_hash_bound(self) -> None:
        accepted = self.report["accepted_run"]
        frame = self.report["exterior_frame"]
        evidence = ROOT / accepted["evidence"]
        self.assertRegex(accepted["runner_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(), accepted["result_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(), accepted["tty_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "guest-populated-exterior-frame.ppm").read_bytes()).hexdigest(), frame["sha256"])
        self.assertEqual(
            hashlib.sha256((evidence / "guest-populated-exterior-readback.txt").read_bytes()).hexdigest(),
            frame["marker_sha256"],
        )
        self.assertEqual(
            hashlib.sha256((evidence / "guest-populated-exterior-readback-ready.txt").read_bytes()).hexdigest(),
            frame["ready_marker_sha256"],
        )
        self.assertEqual(
            hashlib.sha256((evidence / "guest-populated-exterior-frame-verification.json").read_bytes()).hexdigest(),
            frame["independent_verification_sha256"],
        )

    def test_visible_scenery_restored_without_memory_failure(self) -> None:
        accepted = self.report["accepted_run"]
        frame = self.report["exterior_frame"]
        self.assertEqual(accepted["visible_scenery_activation_count"], 56)
        self.assertEqual(accepted["memory_blocked_activation_count"], 0)
        self.assertEqual(accepted["activation_resident_sequence"], [28, 36, 44, 52, 60])
        self.assertEqual(accepted["std_bad_alloc_count"], 0)
        self.assertEqual(accepted["cell_enomem_count"], 0)
        self.assertTrue(accepted["wp1090_populated_exterior_gate_passed"])
        self.assertTrue(frame["independent_verifier_passed"])
        self.assertGreater(frame["world_region_nonblack_pixels"], 600_000)
        self.assertTrue(frame["visible_census_office_exterior_in_rpcs3"])

    def test_broad_world_and_hardware_claims_remain_open(self) -> None:
        decision = self.report["decision"]
        frame = self.report["exterior_frame"]
        self.assertTrue(frame["camera_too_close_to_certify_broad_town_land_or_foliage"])
        self.assertFalse(frame["broad_seyda_neen_environment_claimed"])
        self.assertFalse(decision["broad_exterior_environment_gate_closed"])
        self.assertFalse(decision["full_exterior_grid_streaming_closed"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(frame["physical_ps3_visibility_claimed"])
        self.assertFalse(self.report["hardware"]["package_created"])


if __name__ == "__main__":
    unittest.main()
