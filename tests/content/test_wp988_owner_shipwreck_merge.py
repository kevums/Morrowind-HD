from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp988OwnerShipwreckMergeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.exporter = (
            ROOT / "tools/nif_content_exporter/main.cpp"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_shipwreck_merge_wp988.py"
        ).read_text(encoding="utf-8")
        cls.verification = json.loads(
            (
                ROOT
                / "reports/content/wp988-owner-shipwreck-merge-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp988-owner-shipwreck-merge.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp988-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0167-attribute-dominant-shape-to-owner-shipwreck-merge.md"
        ).read_text(encoding="utf-8")

    def test_exporter_v2_emits_deterministic_transform_metadata(self) -> None:
        for token in (
            "struct TransformNode",
            "blockId = nif.GetBlockID(shape)",
            "traversalOrdinal",
            "localTransform",
            "ancestorChain",
            "globalTransform",
            "root_to_parent",
            'output << "\\\"schema\\\":2',
        ):
            self.assertIn(token, self.exporter)

    def test_formal_verifier_passes_all_static_and_runtime_cross_checks(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(len(self.verification["checks"]), 10)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertIn("EXPECTED_SHAPES", self.verifier)
        self.assertIn("transforms_close", self.verifier)
        self.assertIn("three_run_matrix_and_clip_contract_matches", self.verifier)

    def test_exact_owner_merge_has_the_native_target_topology(self) -> None:
        merge = self.verification["merge"]
        self.assertEqual(merge["shape_count"], 19)
        self.assertEqual(merge["vertices"], 3004)
        self.assertEqual(merge["triangles"], 2509)
        self.assertEqual(merge["indices"], 7527)
        self.assertEqual(
            self.verification["owner"]["nif_path"],
            "meshes/x/ex_de_shipwreck.nif",
        )
        names = {member["name"] for member in merge["members"]}
        self.assertIn("Tri Ex_De_Railing_01 0", names)
        self.assertIn("Tri bottom_railing01 0", names)
        self.assertIn("Tri newcabin 1", names)
        self.assertIn("Tri mast 0", names)

    def test_nested_nif_transforms_are_already_flattened(self) -> None:
        transform = self.verification["transform_audit"]
        self.assertEqual(transform["nonidentity_shape_local_transforms"], 19)
        self.assertEqual(transform["nonidentity_parent_transforms"], 19)
        self.assertEqual(transform["composed_global_transforms_matched"], 19)
        self.assertTrue(all(transform["source_contract"].values()))
        self.assertFalse(transform["nif_ancestor_transform_omission_supported"])
        self.assertFalse(transform["extra_ps3_nif_transform_required"])
        self.assertTrue(transform["extra_ps3_nif_transform_would_double_apply"])

    def test_three_accepted_runs_share_target_matrix_and_clip_contract(self) -> None:
        runtime = self.verification["runtime_cross_check"]
        self.assertEqual(runtime["guard_runs"], 3)
        self.assertEqual(runtime["projection_hash"], "11a107ac15cb05cb")
        self.assertEqual(runtime["model_view_hash"], "2b985e08d57da549")
        self.assertEqual(runtime["positive_w_indices"], 3984)
        self.assertEqual(runtime["negative_w_indices"], 3543)
        self.assertEqual(runtime["near_zero_w_indices"], 0)

    def test_valid_geometry_is_not_suppressed_or_declared_fixed(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["semantic_asset_identity_proved"])
        self.assertTrue(finding["valid_owner_geometry"])
        self.assertTrue(finding["permanent_geometry_suppression_rejected"])
        self.assertFalse(finding["nested_nif_transform_defect_proved"])
        self.assertFalse(finding["malformed_exterior_repaired"])
        self.assertFalse(finding["production_change_adopted"])
        self.assertIn("double-transform valid geometry", self.adr)

    def test_audit_selects_instance_camera_gate_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-989")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-989")
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"], "open_not_tested"
        )
        self.assertFalse(hardware["wp988_hardware_package_created"])
        self.assertFalse(hardware["wp988_hardware_test_requested"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
