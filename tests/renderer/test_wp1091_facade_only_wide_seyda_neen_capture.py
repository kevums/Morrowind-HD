import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1091-facade-only-wide-seyda-neen-capture.json"
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1091-ps3-wide-seyda-neen-readback.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1091.sh"
STAGER = ROOT / "tools/stage_owned_base_morrowind_wide_seyda_neen_wp1091.py"
RUNNER = ROOT / "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1"


class Wp1091FacadeOnlyWideCaptureContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_inputs_are_hash_bound(self) -> None:
        self.assertEqual(hashlib.sha256(OVERLAY.read_bytes()).hexdigest(), self.report["implementation"]["overlay_sha256"])
        self.assertEqual(hashlib.sha256(PACKAGER.read_bytes()).hexdigest(), self.report["nativepack"]["package_script_sha256"])
        self.assertEqual(hashlib.sha256(STAGER.read_bytes()).hexdigest(), self.report["diagnostic_stage"]["stager_sha256"])

    def test_stage_is_base_only_and_derived_from_wp1090(self) -> None:
        stage = self.report["diagnostic_stage"]
        self.assertEqual(stage["source_stage_work_package"], "WP-1090")
        self.assertEqual(stage["registered_content"], ["Morrowind.esm"])
        self.assertTrue(stage["base_morrowind_only"])
        self.assertFalse(stage["final_expansion_support_claimed"])
        self.assertIn("WIDE_SEYDA_NEEN_SENTINEL", self.stager)

    def test_capture_uses_controller_aim_and_bounded_settling(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(implementation["resident_target"], 76)
        self.assertEqual(implementation["activation_budget"], 8)
        self.assertEqual(implementation["memory_floor_bytes"], 8 * 1024 * 1024)
        self.assertTrue(implementation["ordinary_controller_camera_aim"])
        self.assertFalse(implementation["direct_player_position_write"])
        self.assertFalse(implementation["direct_teleport"])
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTX", self.overlay)

    def test_accepted_evidence_and_frame_are_hash_bound(self) -> None:
        accepted = self.report["accepted_run"]
        frame = self.report["frame"]
        evidence = ROOT / accepted["evidence"]
        # The accepted hash records the cumulative runner at run time; later
        # diagnostic parsers are intentionally appended to that same runner.
        self.assertRegex(accepted["runner_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(), accepted["result_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(), accepted["tty_sha256"])
        self.assertEqual(hashlib.sha256((evidence / "guest-wide-seyda-neen-frame.ppm").read_bytes()).hexdigest(), frame["sha256"])
        self.assertEqual(hashlib.sha256((evidence / "guest-wide-seyda-neen-frame-verification.json").read_bytes()).hexdigest(), frame["verification_sha256"])

    def test_runtime_reaches_76_without_memory_failure_and_finishes_route(self) -> None:
        accepted = self.report["accepted_run"]
        self.assertEqual(accepted["resident_sequence_after_trigger"], [60, 68, 76])
        self.assertEqual(accepted["visible_scenery_activation_count"], 72)
        self.assertEqual(accepted["memory_blocked_count"], 0)
        self.assertEqual(accepted["class_choice_complete_count"], 1)
        self.assertEqual(accepted["std_bad_alloc_count"], 0)
        self.assertTrue(accepted["wp1091_wide_seyda_neen_gate_passed"])

    def test_facade_frame_is_not_misclassified_as_broad_world(self) -> None:
        frame = self.report["frame"]
        decision = self.report["decision"]
        self.assertTrue(frame["independent_verifier_passed"])
        self.assertTrue(frame["rejected_as_broad_environment_proof"])
        self.assertFalse(decision["wide_seyda_neen_environment_gate_closed"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(frame["physical_ps3_visibility_claimed"])
        self.assertFalse(self.report["hardware"]["package_created"])


if __name__ == "__main__":
    unittest.main()
