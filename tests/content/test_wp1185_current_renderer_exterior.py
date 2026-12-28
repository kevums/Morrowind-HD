from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-current-renderer-exterior-rpcs3-wp1185.ps1"
RUNNER = ROOT / "scripts/run-native-menu-exterior-readback-rpcs3-wp1177.ps1"
REPORT = ROOT / "docs/wp1185-current-renderer-exterior-baseline.md"


class CurrentRendererExteriorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = REPORT.read_text(encoding="utf-8")

    def test_stage_keeps_exact_renderer_baseline_and_one_route_gate(self) -> None:
        for sentinel in (
            "wp968-terrain-base-opaque.enabled",
            "wp970-terrain-blend-native.enabled",
            "wp976-terrain-blend-second-layer.enabled",
            "wp1134-terrain-blend-third-write-normals.enabled",
            "wp961-door-activation.enabled",
        ):
            self.assertIn(sentinel, self.stager)
        self.assertIn("production_renderer_sentinel_count = 15", self.stager)
        self.assertIn("route_sentinel_count = 1", self.stager)
        self.assertIn("correct_water_rendering_claimed = $false", self.stager)
        self.assertIn("correct_distant_object_rendering_claimed = $false", self.stager)

    def test_exterior_runner_accepts_pinned_later_image(self) -> None:
        for token in (
            "$ExpectedWorkPackage",
            "$ExpectedEbootSha256.ToLowerInvariant()",
            "$RunnerWorkPackage",
            "'-PpuDecoder', $PpuDecoder",
            "'-MaxLlvmCompileThreads', $MaxLlvmCompileThreads",
            "work_package = $ExpectedWorkPackage",
        ):
            self.assertIn(token, self.runner)

    def test_accepted_baseline_records_renderer_and_evidence_boundaries(self) -> None:
        for token in (
            "36 terrain-base leaves",
            "71 terrain-blend leaves",
            "zero rejects",
            "ripple render targets remain intentionally disabled",
            "current WP1120",
            "historical WP1118 sentinel",
            "Physical PS3 water quality",
        ):
            self.assertIn(token, self.report)


if __name__ == "__main__":
    unittest.main()
