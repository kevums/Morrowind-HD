from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp986IdentityOverlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.sink_header = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp"
        ).read_text(encoding="utf-8")
        cls.packet = (
            ROOT / "platform/ps3/renderer/NativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.backend_header = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.fragment = (
            ROOT / "platform/ps3/rsx/shaders/diagnostic_constant_color.fcg"
        ).read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_identity_overlay_rpcs3_wp986.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_identity_overlay_rpcs3_wp986.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp986-owned-goty-identity-overlay-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp986-identity-overlay-rpcs3-0003/"
                "verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp986-identity-overlay.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp986-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0165-map-dominant-worldlit-identities-full-frame.md"
        ).read_text(encoding="utf-8")

    def test_overlay_is_release_disabled_and_runs_after_ordinary_sources(self) -> None:
        for token in (
            "wp986-identity-overlay.enabled",
            "wp986IdentityOverlayEnabled()",
            "finishWp986IdentityOverlay()",
            "source_submitted_first=1",
            "release_default=0",
        ):
            self.assertIn(token, self.sink)
        self.assertIn("finishWp986IdentityOverlay()", self.sink_header)

    def test_shape_key_is_stable_and_fail_closed(self) -> None:
        self.assertIn("selection_key=vertices_triangles_occurrence", self.sink)
        self.assertIn("entry.vertexCount == target.vertices", self.sink)
        self.assertIn("entry.triangleCount == target.triangles", self.sink)
        self.assertIn("matchCount != target.expectedOccurrences", self.sink)
        self.assertIn("OPENMW_PS3_WP986_IDENTITY_OVERLAY_MISMATCH", self.sink)
        self.assertEqual(
            self.stage["identity_overlay_selection_key"],
            "vertices_triangles_occurrence",
        )
        self.assertTrue(
            self.stage["identity_overlay_fail_closed_on_signature_mismatch"]
        )

    def test_eight_prepatched_constant_color_variants_are_reflected(self) -> None:
        self.assertIn("float4 identityColor", self.fragment)
        self.assertIn("diagnostic_constant_color.fcg", self.cmake)
        self.assertIn("Wp986IdentityPaletteSize = 8", self.backend_header)
        self.assertIn("mDiagnosticIdentityFragmentVariants", self.backend_header)
        self.assertIn("patchFragmentConstant", self.backend)
        self.assertIn("fragmentConstantMatches", self.backend)
        self.assertIn("mDiagnosticConstantColor", self.backend)
        self.assertIn("diagnosticWp986IdentityPaletteIndex", self.packet)

    def test_overlay_reuses_source_state_and_allows_equal_depth_labels(self) -> None:
        self.assertIn("NativeDrawPacket overlay = entry.packet", self.sink)
        self.assertIn(
            "overlay.depthCompare = Renderer::DepthCompare::LessOrEqual", self.sink
        )
        self.assertIn("overlay.depthWrite = false", self.sink)
        self.assertIn("overlay.blendMode = Renderer::NativeBlendMode::Disabled", self.sink)
        self.assertIn("overlay.alphaTest = false", self.sink)
        self.assertIn("depth_compare=less_equal", self.backend)
        self.assertEqual(self.stage["identity_overlay_depth_compare"], "less_equal")

    def test_epoch_replay_and_door_readback_wait_are_end_to_end(self) -> None:
        self.assertIn("mWp986IdentityOverlayEpoch", self.sink)
        self.assertIn("diagnosticWp986IdentityOverlayEpoch", self.packet)
        self.assertIn("replay_until_readback=1", self.sink)
        self.assertIn("IdentityOverlayReadyMarkerPath", self.device)
        self.assertIn("mDoorTransitionReadbackWaitForWp986", self.device)
        self.assertIn("wait_for_wp986=%u", self.device)
        self.assertIn("identity-overlay-ready.txt", self.runner)
        self.assertTrue(self.stage["identity_overlay_replays_until_door_readback"])
        self.assertTrue(self.stage["identity_overlay_epoch_traced_end_to_end"])

    def test_stage_and_linked_image_are_owner_only_rpcs3_contracts(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-986")
        self.assertEqual(self.stage["stage_files"], 382)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "b5f8272cd844f303aefd8e1f113c201b8f3bd1cf4eabaf00d210a9e103ab357f",
        )
        self.assertEqual(
            self.stage["linked_elf_sha256"],
            "3c82ea49532a087a3c94a7d88465ce4516749ede575e5e086cdb4d4c0ef91724",
        )
        self.assertEqual(self.stage["identity_overlay_target_count"], 8)
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertTrue(self.stage["rpcs3_only"])
        self.assertFalse(self.stage["physical_hardware_target"])

    def test_formal_verifier_accepts_dominant_masks_only(self) -> None:
        self.assertIn("EXPECTED_EVIDENCE_HASHES", self.verifier)
        self.assertTrue(self.verification["passed"])
        self.assertTrue(all(self.verification["checks"].values()))
        metrics = self.verification["metrics"]
        self.assertEqual(metrics["selected"], 8)
        self.assertEqual(metrics["submitted"], 8)
        self.assertEqual(metrics["total_exact_palette_pixels"], 230519)
        self.assertEqual(
            metrics["visible_palette_colors"],
            ["green", "yellow", "cyan", "orange"],
        )
        self.assertEqual(metrics["palette_raster"]["cyan"]["bbox"], [0, 0, 1279, 719])
        self.assertEqual(metrics["palette_raster"]["cyan"]["exact_pixels"], 101382)
        self.assertFalse(self.verification["finding"]["semantic_mesh_name_proved"])

    def test_audit_and_hardware_boundaries_select_wp987_without_claiming_fix(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-987")
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-987")
        self.assertFalse(self.report["finding"]["semantic_mesh_name_proved"])
        self.assertFalse(self.report["finding"]["malformed_exterior_repaired"])
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertFalse(hardware["wp986_hardware_package_created"])
        self.assertFalse(hardware["wp986_hardware_test_requested"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        self.assertIn("visual screen-region inference", self.adr)


if __name__ == "__main__":
    unittest.main()
