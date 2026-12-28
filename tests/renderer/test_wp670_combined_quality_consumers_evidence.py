from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/renderer/wp670-combined-quality-consumers.json"


class Wp670CombinedQualityConsumersEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.policy = (
            ROOT / "platform/ps3/renderer/CombinedLoadPerformancePolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.device = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.runtime = (
            ROOT / "platform/ps3/renderer/OpenMwPerformanceRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp670-combined-quality-consumers.patch"
        ).read_text(encoding="utf-8")
        cls.probe = (
            ROOT / "platform/ps3/rsx/combined_load_probe_main.cpp"
        ).read_text(encoding="utf-8")

    def test_all_optional_directives_have_consumers_and_required_paths_remain(self) -> None:
        self.assertEqual(
            set(self.evidence["consumed_directives"]),
            {
                "presentation_filter_allowed",
                "shadow_cascade_budget",
                "distant_terrain_percent_budget",
            },
        )
        self.assertEqual(self.evidence["pending_consumer_integration"], [])
        self.assertEqual(
            set(self.evidence["required_paths_preserved"]),
            {"move_tracking", "tracked_hands", "stereo_eyes", "fixed_ui"},
        )
        self.assertIn("maximumShadowCascades", self.policy)
        self.assertIn("distantTerrainPercent", self.policy)

    def test_shadow_budget_suppresses_native_work_but_preserves_bindings(self) -> None:
        shadow = self.evidence["shadow_consumer"]
        self.assertTrue(shadow["suppressed_native_begin_end"])
        self.assertTrue(shadow["suppressed_native_caster_draws"])
        self.assertTrue(shadow["neutral_texture_published_on_world_ensure"])
        self.assertTrue(shadow["fixed_three_cascade_shader_contract_preserved"])
        self.assertTrue(shadow["osg_bin_extraction_still_occurs"])
        self.assertIn("shouldRenderShadowCascade(request)", self.bridge)
        self.assertIn("if (mShadowSuppressed)", self.bridge)
        self.assertIn("shouldRenderCombinedLoadShadowCascade", self.device)
        self.assertIn("neutralCascadesPublished", self.device)

    def test_terrain_scaling_is_bounded_to_terrain_worlds(self) -> None:
        terrain = self.evidence["terrain_consumer"]
        self.assertEqual(terrain["full_protect_minimum_scale"], [1.0, 0.75, 0.5])
        self.assertFalse(terrain["camera_far_plane_changed"])
        self.assertFalse(terrain["fog_changed"])
        self.assertFalse(terrain["object_paging_changed"])
        self.assertIn("combinedLoadDistantTerrainScale", self.runtime)
        self.assertIn("setPs3TerrainViewDistanceScale", self.runtime)
        self.assertIn("mWorldspaceChunks", self.overlay)
        self.assertIn("mTerrain->setViewDistance(terrainViewDistance)", self.overlay)
        self.assertNotIn("mCamera->set", self.overlay)

    def test_cell_and_rpcs3_evidence_is_bounded(self) -> None:
        cell = self.evidence["verification"]["cell_gcc13"]
        self.assertTrue(cell["full_openmw_linked"])
        self.assertEqual(cell["full_openmw_single_toc_margin_bytes"], 14_000)
        precheck = self.evidence["rpcs3"]["forced_consumer_precheck"]
        self.assertEqual(precheck["quality_tier"], "protect_gameplay")
        self.assertEqual(precheck["shadow_admissions"], 3)
        self.assertEqual(precheck["shadow_passes_suppressed"], 1)
        runtime = self.evidence["rpcs3"]["runtime_result"]
        self.assertTrue(runtime["passed"])
        self.assertEqual(runtime["surface"], [1920, 1080])
        self.assertEqual(runtime["cadence_missed_slots"], 0)
        self.assertFalse(runtime["required_maximum_load"])
        self.assertIn("quality_consumer=%u", self.probe)

    def test_wp660_hardware_checkpoint_remains_required(self) -> None:
        checkpoint = self.evidence["current_hardware_checkpoint"]
        package = ROOT / checkpoint["package"]
        self.assertEqual(package.stat().st_size, checkpoint["bytes"])
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            checkpoint["sha256"],
        )
        self.assertEqual(checkpoint["xmb_title"], "OpenMW PS3 WP660 Handoff Trace")
        self.assertIn("wp530_startup_trace", checkpoint["required_handoff_trace"])
        self.assertFalse(checkpoint["wp670_game_package_created"])

    def test_source_identity_is_tied_to_the_implementation_snapshot(self) -> None:
        snapshot = self.evidence["source_snapshot"]
        for certificate in snapshot["files"].values():
            source = subprocess.check_output(
                ["git", "show", f"{snapshot['commit']}:{certificate['path']}"],
                cwd=ROOT,
            )
            self.assertEqual(len(source), certificate["bytes"])
            self.assertEqual(
                hashlib.sha256(source).hexdigest(), certificate["sha256"]
            )


if __name__ == "__main__":
    unittest.main()
