from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp989ShipwreckPlacementTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_shipwreck_placement_wp989.py"
        ).read_text(encoding="utf-8")
        cls.verification = json.loads(
            (
                ROOT
                / "reports/content/wp989-shipwreck-placement-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp989-shipwreck-placement.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp989-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0168-factor-owner-shipwreck-instance-and-camera.md"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_owner_and_runtime_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(len(self.verification["checks"]), 10)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertIn("parse_owner_cells", self.verifier)
        self.assertIn("parse_target_trace", self.verifier)

    def test_exact_owner_reference_and_destination_are_retained(self) -> None:
        owner = self.verification["owner"]
        self.assertEqual(owner["shipwreck"]["cell_grid"], [16, 4])
        self.assertEqual(owner["shipwreck"]["refnum"], 225362)
        self.assertEqual(owner["shipwreck"]["id"], "ex_de_shipwreck")
        self.assertEqual(owner["interior_door"]["refnum"], 318216)
        self.assertEqual(
            owner["interior_door"]["destination_position_rotation_radians"][:3],
            [132578.84375, 37549.3828125, 403.3595275878906],
        )

    def test_target_is_the_wp988_owner_merge_with_stable_runtime_contract(self) -> None:
        target = self.verification["runtime"]["target"]
        self.assertEqual(target["vertices"], 3004)
        self.assertEqual(target["triangles"], 2509)
        self.assertEqual(target["indices"], 7527)
        self.assertEqual(target["projection_hash"], "11a107ac15cb05cb")
        self.assertEqual(target["model_view_hash"], "2b985e08d57da549")
        self.assertEqual(target["positive_w_indices"], 3984)
        self.assertEqual(target["negative_w_indices"], 3543)

    def test_owner_instance_factors_to_destination_xy_and_yaw(self) -> None:
        factor = self.verification["factorization"]
        self.assertLess(factor["rigid_identity_max_abs_error"], 1e-6)
        self.assertLess(factor["camera_xy_distance_from_destination"], 2.0)
        self.assertLess(factor["yaw_difference_degrees"], 0.0001)
        self.assertFalse(factor["destination_z_retained_at_trace"])
        self.assertLess(factor["camera_minus_destination"][2], -300.0)

    def test_source_path_exposes_forced_trace_down_as_next_boundary(self) -> None:
        source = self.verification["source_contract"]
        self.assertTrue(all(source.values()))
        finding = self.report["finding"]
        self.assertEqual(
            finding["leading_gate"],
            "vertical player placement and collision support across the door transition",
        )
        self.assertFalse(finding["production_fix_justified"])
        self.assertIn("cannot distinguish", self.adr)

    def test_wp989_changes_no_behavior_or_hardware_target(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["production_change_adopted"])
        self.assertFalse(finding["malformed_exterior_repaired"])
        self.assertFalse(
            self.verification["runtime"]["new_rpcs3_run_performed"]
        )
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp989_hardware_package_created"])
        self.assertFalse(hardware["wp989_hardware_test_requested"])
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])

    def test_full_audit_selects_wp990_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-990")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-990")


if __name__ == "__main__":
    unittest.main()
