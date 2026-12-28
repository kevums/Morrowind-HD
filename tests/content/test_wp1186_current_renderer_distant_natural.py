from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-current-renderer-distant-natural-rpcs3-wp1186.ps1"
CURRENT_ELF = (
    ROOT
    / "artifacts/diagnostics/wp1182-post-chargen-visible-ui-nativepack-v4"
    / "openmw-wp1182-linked.elf"
)


class CurrentRendererDistantNaturalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_stage_reuses_exact_current_exterior_baseline(self) -> None:
        self.assertIn("stage-current-renderer-exterior-rpcs3-wp1185.ps1", self.stager)
        self.assertIn("source_work_package = 'WP-1185-CURRENT-RENDERER-EXTERIOR'", self.stager)
        self.assertIn("production_renderer_sentinel_count = 15", self.stager)
        self.assertIn("route_sentinel_count = 1", self.stager)
        self.assertIn("comparison_sentinel_count = 1", self.stager)

    def test_current_semantics_are_not_mislabeled_as_structure_only(self) -> None:
        for token in (
            "wp1120_natural_control_via_historical_wp1118_sentinel",
            "distant_bitter_coast_trees = $true",
            "distant_terrain_rocks = $true",
            "distant_ground_cover = $false",
            "distant_actors = $false",
            "distant_small_flora = $false",
            "production_policy_promoted = $false",
        ):
            self.assertIn(token, self.stager)

    def test_exact_current_elf_contains_compatibility_gate_and_wp1120_mode(self) -> None:
        image = CURRENT_ELF.read_bytes()
        self.assertIn(b"wp1118-distant-structure-tier.enabled", image)
        self.assertIn(b"OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL", image)


if __name__ == "__main__":
    unittest.main()
