from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp795NativeWorldPresentationRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = (
            ROOT / "scripts/run-native-world-presentation-rpcs3-wp795.ps1"
        ).read_text(encoding="utf-8")

    def test_runner_reuses_the_pinned_strict_base_gate(self) -> None:
        self.assertIn("run-game-shell-rpcs3-wp705.ps1", self.runner)
        self.assertIn("'-WorkPackage', 'WP-795'", self.runner)
        for switch in (
            "-RequireRendererHandoff",
            "-RequireEngineLoop",
            "-RequireCellActivation",
            "-RequireNativeWorldActive",
            "-RequireNativeWorldMarkerFile",
        ):
            self.assertIn(switch, self.runner)

    def test_runner_can_request_real_rsx_rasterization(self) -> None:
        self.assertIn("[switch] $UseVideoRenderer", self.runner)
        self.assertIn("$arguments += '-UseVideoRenderer'", self.runner)

    def test_runner_forwards_the_required_content_file(self) -> None:
        self.assertIn("[string] $RequiredContentFile", self.runner)
        self.assertIn("'-RequiredContentFile', $RequiredContentFile", self.runner)

    def test_runner_captures_only_the_wp795_guest_trace(self) -> None:
        self.assertIn(
            "dev_hdd0\\tmp\\openmw_ps3_wp795_native_world_present_trace.txt",
            self.runner,
        )
        self.assertIn("guest-native-world-present-trace.txt", self.runner)
        self.assertIn("Remove-Item -LiteralPath $guestPresentationTrace", self.runner)
        self.assertIn("Copy-Item -LiteralPath $guestPresentationTrace", self.runner)

    def test_runner_requires_the_complete_ordered_presentation_sequence(self) -> None:
        for status in (
            "'requested'",
            "'world_frame_ended'",
            "'filter_ready'",
            "'presented'",
        ):
            self.assertIn(status, self.runner)
        self.assertIn("$expectedStages = @(1, 2, 3, 4)", self.runner)
        self.assertIn("Compare-Object $stages $expectedStages", self.runner)
        self.assertIn("Compare-Object $statuses $expectedStatuses", self.runner)
        self.assertIn("$worldDraws -ge 1", self.runner)
        self.assertIn("$geometryUploads -ge 1", self.runner)

    def test_runner_promotes_presentation_into_the_final_result(self) -> None:
        for field in (
            "native_world_present_trace_required",
            "native_world_present_trace_observed",
            "native_world_present_stage_sequence",
            "native_world_present_status_sequence",
            "native_world_presented",
            "native_world_present_world_draws",
            "native_world_present_geometry_uploads",
            "wp795_gate_passed",
        ):
            self.assertIn(field, self.runner)
        self.assertIn("$result.passed = $gatePassed", self.runner)


if __name__ == "__main__":
    unittest.main()
