from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp984-matrix-convention-anchor-rpcs3-0001"


class Wp984MatrixConventionAnchorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.packet = (ROOT / "platform/ps3/renderer/NativeWorldBackend.hpp").read_text(
            encoding="utf-8"
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.shader = (
            ROOT / "platform/ps3/rsx/shaders/world_lit_branch_free_primary.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_matrix_convention_anchor_rpcs3_wp984.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_matrix_convention_anchor_rpcs3_wp984.py"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp984-owned-goty-matrix-convention-anchor-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "verification.json").read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp984-matrix-convention-anchor.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp984-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0163-prove-native-worldlit-matrix-convention.md"
        ).read_text(encoding="utf-8")

    def test_osg_to_cg_static_chain_transposes_then_multiplies_p_m(self) -> None:
        self.assertIn("source(column, row)", self.bridge)
        self.assertIn("OSG composes row vectors (v * M)", self.bridge)
        self.assertIn("multiplyMatrix(", self.sink)
        self.assertIn("anchor.projection, anchor.modelView", self.sink)
        self.assertIn("mul(modelViewProjection, position)", self.shader)

    def test_anchor_is_release_disabled_and_additive(self) -> None:
        for token in (
            "wp984-matrix-convention-anchor.enabled",
            "wp984MatrixConventionAnchorEnabled()",
            "anchor.diagnosticWorldVertexConstantFragment = true",
            "anchor.diagnosticWp984MatrixConventionAnchor = true",
            "anchor.depthTest = false",
            "anchor.depthWrite = false",
            "anchor.cullMode = Renderer::CullMode::None",
        ):
            self.assertIn(token, self.sink)
        source_submit = self.sink.index("if (!mBackend.submit(packet))")
        anchor_gate = self.sink.index("const bool wp984MatrixAnchor")
        self.assertLess(source_submit, anchor_gate)

    def test_asymmetric_anchor_has_four_declared_regions(self) -> None:
        regions = self.stage["matrix_convention_anchor_candidate_regions"]
        self.assertEqual(
            regions,
            {
                "projection_times_model_view": "upper_center",
                "model_view_times_projection": "lower_left",
                "transpose_projection_times_model_view": "lower_right",
                "transpose_model_view_times_projection": "upper_right",
            },
        )
        self.assertEqual(len(set(regions.values())), 4)

    def test_native_trace_records_reflection_and_exact_upload_contract(self) -> None:
        self.assertIn("diagnosticWp984MatrixConventionAnchor", self.packet)
        for token in (
            "OPENMW_PS3_WP984_RSX_MATRIX_ANCHOR",
            "mvp_constant_index=%u",
            "mvp_constant_type=%u",
            "mvp_constant_count=%u",
            "upload=four_raw_float4_rows",
            "rsx_mvp_upload=",
        ):
            self.assertIn(token, self.backend)

    def test_stage_is_owner_only_rpcs3_and_not_hardware(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-984")
        self.assertEqual(self.stage["stage_files"], 382)
        self.assertEqual(
            self.stage["eboot_sha256"],
            "bfcc2bf010a7c2cacd30551452dd3a0c740435053e3a7b2caf3078351eb6d5a9",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertTrue(self.stage["rpcs3_only"])
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.stage["matrix_convention_anchor_release_default"])

    def test_runner_captures_trace_and_accepts_wp984(self) -> None:
        self.assertIn("'WP-984'", self.runner)
        self.assertIn("openmw_ps3_wp984_matrix_convention_anchor.txt", self.runner)
        self.assertIn("matrix-convention-anchor.txt", self.runner)
        self.assertIn("matrix_convention_anchor_trace", self.stager)

    def test_formal_verifier_proves_only_projection_times_model_view(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        metrics = self.formal["metrics"]
        self.assertEqual(metrics["exact_magenta_pixels"], 12945)
        self.assertEqual(
            metrics["candidate_ranking"][0], "projection_times_model_view"
        )
        candidates = metrics["candidate_coverage"]
        self.assertEqual(
            candidates["projection_times_model_view"]["magenta_coverage"], 1.0
        )
        for name, candidate in candidates.items():
            if name != "projection_times_model_view":
                self.assertEqual(candidate["magenta_coverage"], 0.0)
        self.assertIn("physical_ps3_evidence", self.verifier)
        self.assertFalse(self.formal["evidence_scope"]["physical_ps3_evidence"])

    def test_report_adr_and_audit_reject_simple_matrix_cause(self) -> None:
        finding = self.report["finding"]
        self.assertEqual(
            finding["native_raster_convention"], "projection_times_model_view"
        )
        self.assertTrue(finding["simple_row_column_major_cause_rejected"])
        self.assertTrue(finding["simple_matrix_multiplication_order_cause_rejected"])
        self.assertFalse(finding["source_exterior_rendering_correct"])
        self.assertFalse(finding["production_matrix_change_adopted"])
        self.assertIn("12,945 exact magenta pixels", self.adr)
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)

    def test_hardware_gates_remain_separate_and_wp985_is_selected(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertTrue(hardware["shared_engine_infrastructure"])
        self.assertTrue(hardware["tes3mp_extra_session_network_layer"])
        self.assertFalse(hardware["wp984_hardware_package_created"])
        self.assertFalse(hardware["wp984_hardware_test_requested"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-985")
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-985")


if __name__ == "__main__":
    unittest.main()
