import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-native-menu-exterior-readback-rpcs3-wp1177.ps1"
RUNNER = ROOT / "scripts/run-native-menu-exterior-readback-rpcs3-wp1177.ps1"
DEVICE = ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
REPORT = ROOT / "reports/renderer/wp1177-native-menu-exterior-readback.json"
AUDIT = ROOT / "reports/dependencies/wp1177-product-requirements-audit-delta.json"


class NativeMenuExteriorReadbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    def test_exact_wp1175_image_is_reused(self) -> None:
        self.assertIn("stage-owned-main-menu-focus-rpcs3-wp1175.ps1", self.stager)
        self.assertIn(
            "31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22",
            self.stager,
        )
        self.assertIn("cell_image_changed = $false", self.stager)

    def test_existing_door_transition_readback_is_enabled(self) -> None:
        self.assertIn("wp961-door-activation.enabled", self.stager)
        self.assertIn("initial_wp800_readback_retained = $true", self.stager)
        self.assertIn("reason=%s", self.device)
        self.assertIn("wp961_door_transition", self.device)

    def test_runner_requires_ordered_controller_transition(self) -> None:
        for marker in ("stage=press", "stage=release", "stage=complete"):
            self.assertIn(marker, self.runner)
        self.assertIn("destination_type=exterior grid_x=16 grid_y=4", self.runner)
        self.assertIn("Loading cell Azura''s Coast Region", self.runner)

    def test_runner_requires_direct_exterior_pixels_and_no_fatal(self) -> None:
        self.assertIn("world_nonblack", self.runner)
        self.assertIn("image_written=1 passed=1", self.runner)
        self.assertIn("Native UI packet rejected", self.runner)
        self.assertIn("wp1177_gate_passed", self.runner)

    def test_no_hardware_claim_or_request(self) -> None:
        for source in (self.stager, self.runner):
            self.assertIn("physical_ps3_evidence = $false", source)
            self.assertIn("hardware_test_requested = $false", source)
        self.assertFalse(self.report["evidence_boundary"]["physical_ps3_evidence"])
        self.assertFalse(self.report["evidence_boundary"]["hardware_test_requested"])

    def test_report_accepts_immediate_exterior_but_not_broad_world(self) -> None:
        runtime = self.report["runtime"]
        self.assertTrue(runtime["gate_passed"])
        self.assertEqual(runtime["world_region_nonblack_pixels"], 691191)
        visual = self.report["visual_inspection"]
        self.assertFalse(visual["buildings_visible"])
        self.assertFalse(visual["foliage_visible"])
        self.assertFalse(visual["broad_world_complete"])
        self.assertFalse(visual["blank_beyond_bridge_concern_closed"])

    def test_audit_routes_next_to_controller_roaming(self) -> None:
        next_gap = self.audit["next_independently_testable_gap"]
        self.assertEqual(next_gap["work_package"], "WP-1178")
        self.assertTrue(any(
            "normal controller actions" in item
            for item in next_gap["acceptance"]
        ))
        self.assertIn("RPCS3 first", next_gap["hardware_test_policy"])


if __name__ == "__main__":
    unittest.main()
