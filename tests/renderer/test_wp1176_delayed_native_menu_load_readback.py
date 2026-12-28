import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-delayed-native-menu-load-readback-rpcs3-wp1176.ps1"
DEVICE = ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
REPORT = ROOT / "reports/renderer/wp1176-delayed-native-menu-load-readback.json"
AUDIT = ROOT / "reports/dependencies/wp1176-product-requirements-audit-delta.json"


class DelayedNativeMenuLoadReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    def test_stage_reuses_the_exact_wp1175_image(self) -> None:
        self.assertIn("stage-owned-main-menu-focus-rpcs3-wp1175.ps1", self.stager)
        self.assertIn(
            "31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22",
            self.stager,
        )

    def test_existing_delayed_capture_path_is_enabled(self) -> None:
        self.assertIn("wp1052-canonical-new-game.enabled", self.stager)
        self.assertIn("canonical_readback_delay_frames = 120", self.stager)
        self.assertIn("CanonicalNewGameReadbackDelayFrames = 120", self.device)

    def test_acceptance_excludes_the_first_loaded_frame(self) -> None:
        self.assertIn("early_readback_is_acceptance_evidence = $false", self.stager)
        self.assertIn("authentic_title_menu_required = $true", self.stager)
        self.assertIn("controller_load_required = $true", self.stager)

    def test_no_hardware_claim_or_request(self) -> None:
        self.assertIn("physical_ps3_evidence = $false", self.stager)
        self.assertIn("hardware_test_requested = $false", self.stager)
        self.assertFalse(self.report["evidence_boundary"]["physical_ps3_evidence"])
        self.assertFalse(self.report["evidence_boundary"]["hardware_test_requested"])

    def test_report_separates_cabin_pixels_from_exterior_transition(self) -> None:
        comparison = self.report["comparison"]
        self.assertEqual(
            comparison["wp1176_delayed_frame"]["world_region_nonblack_pixels"],
            642141,
        )
        self.assertTrue(comparison["wp1176_delayed_frame"]["readback_passed"])
        self.assertFalse(
            self.report["ordinary_controller_hatch"]["exterior_framebuffer_captured"]
        )
        self.assertFalse(
            self.report["ordinary_controller_hatch"]["correct_exterior_rendering_claimed"]
        )

    def test_audit_keeps_the_next_gate_in_rpcs3(self) -> None:
        next_gap = self.audit["next_independently_testable_gap"]
        self.assertEqual(next_gap["work_package"], "WP-1177")
        self.assertIn("RPCS3 first", next_gap["hardware_test_policy"])


if __name__ == "__main__":
    unittest.main()
