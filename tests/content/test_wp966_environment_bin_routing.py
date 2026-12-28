from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp966-environment-bin-routing-rpcs3-0002"


class Wp966EnvironmentBinRoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_environment_bin_routing_rpcs3_wp966.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-environment-bin-routing-rpcs3-wp966.ps1"
        ).read_text(encoding="utf-8")
        cls.door_runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp966-ps3-environment-bin-routing.patch"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge_header = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge_test = (
            ROOT / "tests/renderer/test_osg_render_leaf_bridge.cpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp966-native-environment-bin-routing.json")
            .read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp966-product-requirements-audit.json")
            .read_text(encoding="utf-8")
        )
        cls.result = json.loads(
            (EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.frame = json.loads(
            (EVIDENCE / "door-transition-frame-verification.json")
            .read_text(encoding="utf-8-sig")
        )
        cls.tty = (EVIDENCE / "TTY.log").read_text(
            encoding="utf-8", errors="replace"
        )
        cls.adr = (
            ROOT / "docs/adr/0145-native-environment-render-bin-routing.md"
        ).read_text(encoding="utf-8")

    def test_stage_is_owner_linked_emulator_only_and_hash_pinned(self) -> None:
        for token in (
            "f0330c816679a1904048bedbedf07ccd82ec26ecaacbe781a938c83cee8ce497",
            "7a75c0842e6b9f30ee051b9899f9d9344785bd6f784cdb339050f91b5bf25ab4",
            "wp966-environment-bin-routing.enabled",
            '"native_descendant_matching_callbacks_accepted": True',
            '"owner_content_linked_not_copied"',
            '"payload_manifest_excludes_game_content"',
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)

    def test_overlay_routes_sky_and_terrain_only_on_ps3(self) -> None:
        for token in (
            "apps/openmw/mwrender/sky.cpp",
            "components/terrain/material.cpp",
            "OPENMW_PS3_ENVIRONMENT_BIN_ROUTE",
            'RenderBin_Sky, "OpenMWPS3WorldBin"',
            'firstLayer ? 0 : 1, "OpenMWPS3WorldBin"',
            'RenderBin_Sky, "RenderBin"',
            'firstLayer ? 0 : 1, "RenderBin"',
        ):
            self.assertIn(token, self.overlay)
        self.assertEqual(self.overlay.count("diff --git "), 21)

    def test_bridge_accepts_only_matching_descendant_callbacks(self) -> None:
        for token in (
            "bin.getDrawCallback() != mRootCallback",
            "++mStats.routedCallbackBins",
            "OPENMW_PS3_NATIVE_WORLD_ROUTED_BIN schema=1",
            "descendant_callback=1 accepted=1",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("std::uint32_t routedCallbackBins = 0", self.bridge_header)
        self.assertIn("routedCallbackBins == 2", self.bridge_test)
        self.assertIn("unsupportedBins == 0", self.bridge_test)

    def test_formal_runner_requires_routes_and_material_frame_delta(self) -> None:
        for token in (
            "'-ExpectedStageWorkPackage', 'WP-966'",
            "$skyRoute.Index -lt $terrainRoute.Index",
            "$terrainRoute.Index -lt $routedDescendant.Index",
            "$verification.world_region_bright_pixels -le 100",
            "$verification.world_region_nonblack_pixels -ge",
            "$baselineWorldNonblackPixels",
            "$result.cell_enomem_lines -eq 0",
            "wp966_correct_exterior_rendering_claimed = $false",
            "wp966_malformed_geometry_observed = $true",
            "wp966_physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.runner)
        self.assertIn("'WP-966'", self.door_runner)

    def test_direct_route_markers_and_door_gate_passed(self) -> None:
        markers = [
            "OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=sky bin=-1 native=1",
            "OPENMW_PS3_ENVIRONMENT_BIN_ROUTE schema=1 category=terrain base_bin=0 blend_bin=1 native=1",
            "OPENMW_PS3_NATIVE_WORLD_ROUTED_BIN schema=1 descendant_callback=1 accepted=1",
        ]
        positions = [self.tty.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(self.result["wp961_gate_passed"])
        self.assertTrue(self.result["wp966_gate_passed"])
        self.assertEqual(self.result["wp961_destination_grid_x"], 16)
        self.assertEqual(self.result["wp961_destination_grid_y"], 4)
        self.assertEqual(self.result["wp961_post_transition_frame_world_draws"], 18)

    def test_overbright_symptom_delta_is_pinned(self) -> None:
        self.assertEqual(self.frame["sha256"],
            "1ba6af2f5ab50153cd3b73667100f8a751b5ec70b4a67e1c0332828e8d82068a")
        self.assertEqual(self.frame["first_rgb"], "96bbd1")
        self.assertEqual(self.frame["world_region_bright_pixels"], 6)
        self.assertEqual(self.frame["world_region_nonblack_pixels"], 690952)
        self.assertEqual(self.result["wp966_baseline_first_rgb"], "f5ebe0")
        self.assertEqual(
            self.result["wp966_baseline_world_region_bright_pixels"], 317608
        )
        self.assertEqual(
            self.result["wp966_world_region_bright_pixel_reduction"], 317602
        )
        self.assertTrue(self.result["wp966_overbright_background_symptom_resolved"])

    def test_malformed_exterior_and_physical_boundaries_remain_open(self) -> None:
        self.assertFalse(self.result["wp966_correct_exterior_rendering_claimed"])
        self.assertTrue(self.result["wp966_malformed_geometry_observed"])
        self.assertFalse(self.result["wp966_physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertTrue(self.report["rpcs3"]["malformed_geometry_observed"])
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp966_hardware_package_created"])
        self.assertFalse(hardware["wp966_hardware_test_requested"])

    def test_full_audit_selects_malformed_geometry_as_wp967(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-967")
        self.assertIn("malformed", self.audit["next_work"]["objective"])
        self.assertIn("terrain base geometry", self.audit["next_work"]["first_gate"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)
        self.assertIn("No WP966 hardware package was created", self.adr)
        self.assertIn("no CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
