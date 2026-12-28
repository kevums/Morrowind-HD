from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp972-camera-pass-surface-rpcs3-0003"


class Wp972CameraPassSurfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_camera_pass_surface_rpcs3_wp972.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_camera_pass_surface_rpcs3_wp972.py"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.handoff_header = (
            ROOT / "platform/ps3/osg/OsgNativeShadowHandoff.hpp"
        ).read_text(encoding="utf-8")
        cls.handoff = (
            ROOT / "platform/ps3/osg/OsgNativeShadowHandoff.cpp"
        ).read_text(encoding="utf-8")
        cls.device = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp972-owned-goty-camera-pass-surface-rpcs3-v3/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "camera-pass-surface-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp972-camera-pass-surface.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp972-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0151-prove-orthographic-worldlit-main-display-routing.md"
        ).read_text(encoding="utf-8")

    def test_owner_stage_is_hash_pinned_and_rpc3_only(self) -> None:
        for token in (
            "wp972-camera-pass-surface-nativepack-v3/EBOOT.BIN",
            "7bf06c64c3c2a5bd2a825cea2cf6cbd964207e078ee2b72d508d6a1d9bbd0d18",
            "b7c6fab049e65967b80c0b16f73d0e0f0491ea61bb44c87f5aa2448ca8f88005",
            "camera_pass_bridge_unique_draw_limit",
            "rsx_surface_unique_draw_limit",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-972")
        self.assertIn(
            "wp972-camera-pass-surface.enabled", self.stage["enabled_sentinels"]
        )
        self.assertTrue(self.stage["terrain_blend_selected_submission_enabled"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertIn("'WP-972'", self.runner)

    def test_bridge_trace_is_bounded_to_successful_worldlit_submissions(self) -> None:
        for token in (
            "MaximumUniqueDraws = 128",
            "OPENMW_PS3_WP972_BRIDGE_DRAW",
            "original_program=world_lit",
            "selected_program=world_lit",
            "!prepared || !emitted || !submitted",
            "(wp972Enabled || wp973Enabled)",
            "draw.projection, diagnosticRequest, false",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("bool updateStatistics = true", self.handoff_header)
        self.assertIn("if (updateStatistics)", self.handoff)

    def test_frame_graph_and_allocated_surface_identity_are_observed(self) -> None:
        for token in (
            "OPENMW_PS3_WP972_FRAMEGRAPH",
            'traceWp972FrameGraph("admission"',
            'traceWp972FrameGraph("begin"',
            'traceWp972FrameGraph("end"',
            'traceWp972FrameGraph("ensure"',
            "target.colorAddress != nullptr",
            "target.depthAddress != nullptr",
            "target.allocationBytes != 0",
            "ObservedRsxSurfaceKind::MainDisplay",
        ):
            self.assertIn(token, self.device)
        for token in (
            "OPENMW_PS3_WP972_BACKEND_SHADOW",
            "OPENMW_PS3_WP972_RSX_WORLD_DRAW",
            "surface=%s",
            "shadow_active=%u",
        ):
            self.assertIn(token, self.backend)

    def test_formal_camera_pass_surface_evidence_passes(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["ordinary_records"], 128)
        self.assertEqual(self.formal["bridge_records"], 128)
        self.assertEqual(self.formal["rsx_records"], 128)
        self.assertEqual(
            self.formal["projection_counts"],
            {"orthographic": 121, "perspective": 7},
        )
        self.assertEqual(self.formal["surface_counts"], {"main_display": 128})
        self.assertEqual(self.formal["frame_graph_records"], 0)
        self.assertEqual(self.formal["backend_shadow_records"], 0)
        self.assertEqual(self.formal["ordinary_geometry_projection_pairs"], 60)
        self.assertTrue(
            self.formal["checks"]
            ["rsx_surface_trace_covers_every_source_geometry_projection_pair"]
        )

    def test_report_records_candidate_without_claiming_causal_fix(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["orthographic_world_lit_preserved_as_world_lit"])
        self.assertTrue(finding["orthographic_draws_reach_main_display_surface"])
        self.assertTrue(finding["candidate_main_display_misroute_proven"])
        self.assertFalse(finding["orthographic_draws_match_published_cascade"])
        self.assertFalse(finding["malformed_rendering_causally_proven"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertIn("concrete causal", self.adr)

    def test_rejected_trace_iterations_remain_explicit(self) -> None:
        self.assertEqual(len(self.report["iterations"]), 3)
        self.assertEqual(
            self.report["iterations"][0]["result"],
            "rejected_trace_bound_reset_with_frame_local_sink",
        )
        self.assertEqual(
            self.report["iterations"][1]["result"],
            "rejected_first_attempt_not_successful_submission",
        )
        self.assertEqual(self.report["iterations"][2]["result"], "accepted")

    def test_physical_and_tes3mp_gates_remain_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp972_hardware_package_created"])
        self.assertFalse(hardware["wp972_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)

    def test_full_audit_selects_wp973_ab_gate(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-973")
        self.assertIn("unmatched orthographic WorldLit", self.audit["next_work"]["objective"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-973")


if __name__ == "__main__":
    unittest.main()
