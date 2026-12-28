from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FORMAL = ROOT / "reports/runtime/wp967-environment-census-rpcs3-0004"
VARIANTS = {
    "sky-only": ROOT
    / "reports/runtime/wp967-environment-census-sky-only-rpcs3-0003",
    "terrain-only": ROOT
    / "reports/runtime/wp967-environment-census-terrain-only-rpcs3-0002",
    "combined": ROOT
    / "reports/runtime/wp967-environment-census-combined-rpcs3-0001",
}


class Wp967EnvironmentRouteCensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_environment_census_rpcs3_wp967.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-environment-census-rpcs3-wp967.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay_path = (
            ROOT
            / "overlays/openmw-0.51.0/wp967-ps3-environment-route-census.patch"
        )
        cls.overlay = cls.overlay_path.read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge_header = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge_test = (
            ROOT / "tests/renderer/test_osg_render_leaf_bridge.cpp"
        ).read_text(encoding="utf-8")
        cls.resource_sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp967-native-environment-route-census.json")
            .read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp967-product-requirements-audit.json")
            .read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (FORMAL / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.variant_results = {
            mode: json.loads(
                (path / "door-transition-frame-verification.json").read_text(
                    encoding="utf-8-sig"
                )
            )
            for mode, path in VARIANTS.items()
        }
        cls.variant_tty = {
            mode: (path / "TTY.log").read_text(
                encoding="utf-8", errors="replace"
            )
            for mode, path in VARIANTS.items()
        }
        cls.adr = (
            ROOT / "docs/adr/0146-native-environment-route-census.md"
        ).read_text(encoding="utf-8")

    def test_owner_only_stages_are_hash_pinned_and_mode_explicit(self) -> None:
        for token in (
            "wp967-environment-census-nativepack-v2/EBOOT.BIN",
            "2639c14d98c457a20915f1a44404c2717bac372c8e37d632d07d22598638e400",
            "da55311162484a388b80ce83fdae0e6876d050ae0338a365d2839357474a2a96",
            'ROUTE_MODES = ("sky-only", "terrain-only", "combined")',
            "wp967-environment-census.enabled",
            "wp967-route-sky.enabled",
            "wp967-route-terrain.enabled",
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_preserves_native_release_default_and_desktop(self) -> None:
        for token in (
            "OpenMWPS3SkyEnvironment",
            "OpenMWPS3TerrainBaseEnvironment",
            "OpenMWPS3TerrainBlendEnvironment",
            "/app_home/openmw/wp967-environment-census.enabled",
            "!diagnosticCensus || skyRouteSentinel != nullptr",
            "if (censusSentinel == nullptr)",
            "return true;",
            'RenderBin_Sky, "RenderBin"',
            'firstLayer ? 0 : 1, "RenderBin"',
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(self.overlay.count("diff --git "), 21)
        self.assertEqual(
            hashlib.sha256(self.overlay_path.read_bytes()).hexdigest(),
            "3a6c5bcafb5d9ed47979e1083e3a47af5a993211bb98ccb12bbadd07db9b91b6",
        )

    def test_bridge_retains_category_and_exact_rejection_reason(self) -> None:
        for token in (
            "EnvironmentRouteCategory::Sky",
            "EnvironmentRouteCategory::TerrainBase",
            "EnvironmentRouteCategory::TerrainBlend",
            "RejectReason::DiagnosticRouteSuppressed",
            "mStats.terrainBaseLastReject = reason",
            "mStats.terrainBlendLastReject = reason",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("DiagnosticRouteSuppressed", self.bridge_header)
        self.assertIn("terrainBaseDrawsSubmitted", self.resource_sink)
        self.assertIn("terrainBlendDrawsSubmitted", self.resource_sink)

    def test_compiled_host_fixture_covers_accept_and_reject_paths(self) -> None:
        for token in (
            "testEnvironmentRouteCensus",
            "skyStats.skyDrawsEmitted == 1",
            "terrainBaseStats.terrainBaseLeavesRejected == 1",
            "RejectReason::BlendingEnabled",
            "terrainBlendStats.terrainBlendDrawsEmitted == 1",
        ):
            self.assertIn(token, self.bridge_test)

    def test_formal_reuse_is_read_only_and_clear_color_is_not_a_gate(self) -> None:
        self.assertIn("if (-not $ReuseEvidence)", self.runner)
        self.assertNotIn("if ($ReuseEvidence) { $arguments += '-ReuseEvidence' }", self.runner)
        self.assertIn("clear_color_is_stable_route_discriminator = $false", self.runner)
        self.assertIn("clear_color_used_as_gate = $false", self.runner)
        self.assertIn("framebuffers_distinct_used_as_gate = $false", self.runner)
        self.assertTrue(self.formal["wp967_gate_passed"])
        self.assertFalse(self.formal["clear_color_used_as_gate"])
        self.assertFalse(self.formal["framebuffers_distinct_used_as_gate"])

    def test_exact_causal_census_is_pinned(self) -> None:
        suppressed = (
            "terrain_base_leaves=16 terrain_base_rejected=16 "
            "terrain_base_emitted=0 terrain_base_resource_visited=0 "
            "terrain_base_submitted=0 terrain_base_last=32 "
            "terrain_blend_leaves=33 terrain_blend_rejected=33 "
            "terrain_blend_emitted=0 terrain_blend_resource_visited=0 "
            "terrain_blend_submitted=0 terrain_blend_last=32"
        )
        rejected = suppressed.replace("last=32", "last=20")
        self.assertIn(suppressed, self.variant_tty["sky-only"])
        self.assertIn(rejected, self.variant_tty["terrain-only"])
        self.assertIn(rejected, self.variant_tty["combined"])
        for mode in ("terrain-only", "combined"):
            result = self.formal[mode.replace("-", "_")]
            self.assertEqual(result["terrain_base_leaves"], 16)
            self.assertEqual(result["terrain_base_rejected"], 16)
            self.assertEqual(result["terrain_blend_leaves"], 33)
            self.assertEqual(result["terrain_blend_rejected"], 33)
            self.assertEqual(result["terrain_base_submitted"], 0)
            self.assertEqual(result["terrain_blend_submitted"], 0)

    def test_frames_are_valid_but_not_correct_environment_proof(self) -> None:
        expected = {
            "sky-only": (
                "20735323873532575e95821a4d98ded6fa3661997e7b7e7cdcca65c9b5d217a0",
                "f5ebe0",
            ),
            "terrain-only": (
                "88c0855f782a776a3b5ab339a6793123844bc26cb68b3ba41c8da8b9ee02f905",
                "f5ebe0",
            ),
            "combined": (
                "000db73020c9998ed4ed4d3f8b4a7cba481c12f63b3da1ced14f174a6ef30afd",
                "cee3ff",
            ),
        }
        for mode, (sha256, first_rgb) in expected.items():
            frame = self.variant_results[mode]
            self.assertTrue(frame["passed"])
            self.assertEqual((frame["width"], frame["height"]), (1280, 720))
            self.assertEqual(frame["sha256"], sha256)
            self.assertEqual(frame["first_rgb"], first_rgb)
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertTrue(self.report["rpcs3"]["malformed_stretched_geometry_observed"])
        self.assertFalse(self.report["rpcs3"]["wp966_yellow_orange_band_reproduced"])

    def test_hardware_and_shared_engine_boundaries_remain_explicit(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp967_hardware_package_created"])
        self.assertFalse(hardware["wp967_hardware_test_requested"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No CECHA/B work", self.adr)

    def test_audit_selects_terrain_base_submission_as_wp968(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-968")
        self.assertIn("terrain base pass", self.audit["next_work"]["objective"])
        self.assertIn("terrain-base leaf", self.audit["next_work"]["first_gate"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-968")


if __name__ == "__main__":
    unittest.main()
