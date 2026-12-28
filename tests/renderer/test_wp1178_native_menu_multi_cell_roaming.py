import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-native-menu-multi-cell-roaming-rpcs3-wp1178.ps1"
RUNNER = ROOT / "scripts/run-native-menu-multi-cell-roaming-rpcs3-wp1178.ps1"
REPORT = ROOT / "reports/renderer/wp1178-native-menu-multi-cell-roaming.json"
AUDIT = ROOT / "reports/dependencies/wp1178-product-requirements-audit-delta.json"


class NativeMenuMultiCellRoamingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    def test_exact_current_image_and_authentic_menu_stage_are_reused(self) -> None:
        self.assertIn(
            "stage-native-menu-exterior-readback-rpcs3-wp1177.ps1",
            self.stager,
        )
        self.assertIn(
            "31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22",
            self.stager,
        )
        self.assertIn("cell_image_changed = $false", self.stager)

    def test_roaming_sentinel_and_two_endpoint_readbacks_are_required(self) -> None:
        self.assertIn("wp965-multi-cell-roaming.enabled", self.stager)
        for name in ("roaming-outbound-frame.ppm", "roaming-return-frame.ppm"):
            self.assertIn(name, self.runner)
        self.assertIn("wp1178_readbacks_varied", self.runner)

    def test_route_uses_controller_axes_without_shortcuts(self) -> None:
        for marker in (
            "stage=outbound_begin",
            "stage=outbound",
            "stage=return_begin",
            "stage=return",
        ):
            self.assertIn(marker, self.runner)
        self.assertIn(
            "direct_position_write=0 direct_teleport=0 console=0",
            self.runner,
        )
        self.assertIn("direct_player_position_write = $false", self.stager)
        self.assertIn("direct_teleport = $false", self.stager)

    def test_failure_and_physical_boundaries_are_explicit(self) -> None:
        self.assertIn("WP965_MULTI_CELL_ROAMING_FAIL", self.runner)
        self.assertIn("Native UI packet rejected", self.runner)
        for source in (self.stager, self.runner):
            self.assertIn("physical_ps3_evidence = $false", source)
            self.assertIn("hardware_test_requested = $false", source)

    def test_report_records_ordered_route_and_distinct_endpoint_pixels(self) -> None:
        self.assertEqual(
            self.report["implementation"]["eboot_sha256"],
            "31f3c1af4c4a0e175aa819afd62088f8c803229758961758455d87da7e36fc22",
        )
        self.assertFalse(self.report["implementation"]["cell_image_changed"])
        self.assertEqual(self.report["runtime"]["outbound"]["cell"], "15,4")
        self.assertEqual(self.report["runtime"]["return"]["cell"], "16,4")
        self.assertGreater(self.report["runtime"]["outbound"]["displacement"], 3000)
        self.assertGreater(self.report["runtime"]["return"]["displacement"], 2000)
        self.assertGreater(
            self.report["runtime"]["outbound"]["world_region_nonblack_pixels"],
            600000,
        )
        self.assertGreater(
            self.report["runtime"]["return"]["world_region_nonblack_pixels"],
            600000,
        )
        self.assertTrue(self.report["runtime"]["readbacks_varied"])
        self.assertTrue(self.report["runtime"]["gate_passed"])

    def test_report_keeps_visual_and_physical_limits_open(self) -> None:
        visual = self.report["visual_inspection"]
        self.assertTrue(visual["foliage_visible"])
        self.assertFalse(visual["buildings_visible"])
        self.assertTrue(visual["flat_grey_distant_background_visible"])
        self.assertFalse(visual["broad_world_complete"])
        self.assertFalse(visual["blank_beyond_bridge_concern_closed"])
        boundary = self.report["evidence_boundary"]
        self.assertFalse(boundary["physical_ps3_evidence"])
        self.assertFalse(boundary["hardware_package_created"])
        self.assertFalse(boundary["hardware_test_requested"])

    def test_audit_selects_structure_view_as_next_emulator_gap(self) -> None:
        self.assertTrue(self.audit["single_player_priority"])
        self.assertTrue(self.audit["open_gates"]["structure_bearing_exterior_view"])
        self.assertTrue(self.audit["open_gates"]["correct_distant_sky_and_background"])
        self.assertEqual(
            self.audit["next_independently_testable_gap"]["work_package"],
            "WP-1179",
        )
        self.assertIn(
            "no hardware package or request",
            self.audit["next_independently_testable_gap"]["hardware_test_policy"],
        )


if __name__ == "__main__":
    unittest.main()
