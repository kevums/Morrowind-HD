from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports/runtime/wp971-ordinary-geometry-boundary-rpcs3-0006"


class Wp971OrdinaryGeometryBoundaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_ordinary_geometry_boundary_rpcs3_wp971.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_ordinary_geometry_boundary_rpcs3_wp971.py"
        ).read_text(encoding="utf-8")
        cls.import_verifier = (
            ROOT / "tools/verify_ps3_linked_elf_import_table.py"
        ).read_text(encoding="utf-8")
        cls.resource = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp971-owned-goty-ordinary-geometry-boundary-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "ordinary-geometry-boundary-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp971-ordinary-geometry-boundary.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp971-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0150-bound-ordinary-geometry-camera-pass-diagnostic.md"
        ).read_text(encoding="utf-8")

    def test_owner_stage_is_hash_pinned_bounded_and_not_hardware(self) -> None:
        for token in (
            "wp971-ordinary-geometry-boundary-nativepack-v4/EBOOT.BIN",
            "4b8065081ed0509bfd00abcee3ffe5b47fbc7c5dc6791a248579521bc7939abc",
            "9616f53ca79695ef60aac41c6fca29760866147ccbd59c5be6bf5ea9187ecbf4",
            "ordinary_geometry_unique_draw_limit",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-971")
        self.assertEqual(self.stage["ordinary_geometry_unique_draw_limit"], 128)
        self.assertIn(
            "wp971-ordinary-geometry-boundary.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertTrue(self.stage["terrain_blend_selected_submission_enabled"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertIn("'WP-971'", self.runner)

    def test_trace_is_opt_in_bounded_and_after_successful_submit(self) -> None:
        for token in (
            "Wp971MaximumUniqueOrdinaryDraws = 128",
            "Wp971OrdinaryDrawKey",
            "index_min=%u index_max=%u",
            "positive_w=%u negative_w=%u",
            "projection=",
            "model_view=",
            "mvp=",
            "traceWp971OrdinaryGeometryBoundary",
        ):
            self.assertIn(token, self.resource)
        submit = self.resource.index("if (!mBackend.submit(packet))")
        self.assertGreater(
            self.resource.index("traceWp971OrdinaryGeometryBoundary(", submit),
            submit,
        )
        for token in (
            "MaximumUniqueGeometry = 128",
            "OPENMW_PS3_WP971_RSX_GEOMETRY",
            "vertex_stride=%u",
            "index_type=16 submitted=1",
            "traceWp971RsxGeometryBoundary",
        ):
            self.assertIn(token, self.backend)

    def test_matrix_diagnostic_uses_the_real_osg_to_cg_contract(self) -> None:
        for token in (
            "OSG composes row vectors (v * M)",
            "Cg column vectors (mul(M, v))",
            "source(column, row)",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn(
            "multiplyMatrix(packet.projection, packet.modelView)", self.resource
        )

    def test_formal_trace_closes_index_transform_upload_and_draw_questions(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        trace = self.formal["trace"]
        self.assertEqual(trace["ordinary_draw_records"], 128)
        self.assertEqual(trace["unique_geometry_handles"], 53)
        self.assertEqual(trace["rsx_geometry_records"], 53)
        self.assertEqual(trace["referenced_indices"], 64962)
        self.assertEqual(trace["finite_clip_results"], 64962)
        self.assertEqual(trace["near_zero_w"], 0)
        self.assertTrue(self.formal["checks"]["index_ranges_valid"])
        self.assertTrue(self.formal["checks"]["unique_geometry_matches_rsx"])

    def test_projection_groups_are_ordered_across_the_door_transition(self) -> None:
        groups = self.formal["projection_groups"]
        self.assertEqual(groups["initial_orthographic"]["draws"], 15)
        self.assertEqual(groups["main_perspective"]["draws"], 7)
        self.assertEqual(groups["main_perspective"]["negative_w"], 2075)
        self.assertEqual(groups["exterior_orthographic_a"]["draws"], 53)
        self.assertEqual(groups["exterior_orthographic_b"]["draws"], 53)
        self.assertTrue(
            self.formal["checks"][
                "projection_groups_ordered_across_door_transition"
            ]
        )
        self.assertTrue(
            self.formal["checks"]["two_repeated_exterior_orthographic_traversals"]
        )

    def test_canonical_linked_elf_import_table_is_proven(self) -> None:
        imports = self.formal["linked_elf_import_table"]
        self.assertTrue(imports["passed"])
        self.assertEqual(imports["osabi"], 0x66)
        self.assertEqual(
            imports["import_counts"],
            [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16],
        )
        self.assertEqual(imports["import_count_total"], 640)
        self.assertEqual(imports["fnid_bytes"], 2560)
        self.assertEqual(imports["fstub_bytes"], 2560)
        for token in (
            '".lib.stub"',
            '".rodata.sceFNID"',
            '".data.sceFStub"',
            "all_import_counts_nonzero",
            "fnid_bytes_match_import_counts",
        ):
            self.assertIn(token, self.import_verifier)

    def test_report_does_not_overstate_rendering_or_physical_evidence(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["source_indices_valid"])
        self.assertTrue(finding["native_upload_and_draw_ranges_match"])
        self.assertTrue(
            finding["two_repeated_post_transition_orthographic_traversals"]
        )
        self.assertTrue(finding["active_rsx_surface_not_logged"])
        self.assertFalse(finding["malformed_rendering_root_cause_proven"])
        self.assertFalse(self.report["rpcs3"]["correct_exterior_rendering_claimed"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp971_hardware_package_created"])
        self.assertFalse(hardware["wp971_hardware_test_requested"])

    def test_audit_selects_the_surface_identity_gate_before_a_fix(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-972")
        self.assertIn("active-RSX-surface", self.audit["next_work"]["objective"])
        self.assertEqual(self.report["next_work"]["work_package"], "WP-972")
        self.assertIn("active RSX surface", self.adr)
        self.assertIn("does not yet prove", self.adr)
        self.assertIn("RPCS3 is implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
