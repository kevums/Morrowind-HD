from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp991ShipwreckCollisionSupportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verifier = (
            ROOT / "tools/verify_owned_goty_shipwreck_collision_support_wp991.py"
        ).read_text(encoding="utf-8")
        cls.verification = json.loads(
            (
                ROOT
                / "reports/content/wp991-shipwreck-collision-support-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp991-shipwreck-collision-support.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp991-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT
            / "docs/adr/0170-prove-owner-shipwreck-support-before-runtime-query.md"
        ).read_text(encoding="utf-8")

    def test_formal_static_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(len(self.verification["checks"]), 12)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertIn("emulate_bullet_compound_aabb", self.verifier)
        self.assertIn("clip_to_actor_rectangle", self.verifier)

    def test_exact_owner_collision_export_is_complete(self) -> None:
        collision = self.verification["owner_collision"]
        self.assertEqual(collision["shapes"], 22)
        self.assertEqual(collision["vertices"], 672)
        self.assertEqual(collision["triangles"], 530)
        self.assertTrue(collision["all_excluded_export_shapes_are_collision"])

    def test_bullet_hierarchy_reproduces_wp990_runtime_aabb(self) -> None:
        proof = self.verification["runtime_aabb_proof"]
        self.assertLess(proof["selected_emulated_error"]["max_abs_component"], 0.001)
        self.assertEqual(self.verification["instance"]["physics_order"], "Rx(-x) * Ry(-y) * Rz(-z)")
        self.assertTrue(
            self.verification["checks"]["alternate_rz_ry_rx_factor_is_rejected_by_runtime_aabb"]
        )
        self.assertIn("each rotated child triangle mesh", self.adr)

    def test_walkable_support_crosses_exact_destination_ray(self) -> None:
        ray = self.verification["support_probe"]["center_ray"]
        self.assertEqual(ray["candidate_triangles"], 3)
        self.assertEqual(ray["walkable_triangles"], 3)
        self.assertAlmostEqual(ray["highest_walkable_z"], 319.01392035303445, places=6)
        highest = ray["highest_candidates"][0]
        self.assertEqual(highest["shape_block_id"], 211)
        self.assertEqual(highest["triangle_ordinal"], 14)
        self.assertGreater(highest["normal"][2], 0.95)

    def test_actor_footprint_also_has_walkable_support(self) -> None:
        footprint = self.verification["support_probe"]["actor_footprint"]
        self.assertEqual(footprint["candidate_triangles"], 5)
        self.assertEqual(footprint["walkable_triangles"], 4)
        self.assertAlmostEqual(footprint["highest_walkable_z"], 330.3624152875924, places=6)
        finding = self.verification["finding"]
        self.assertFalse(finding["runtime_shipwreck_miss_explained"])
        self.assertEqual(
            finding["classification"],
            "walkable_center_support_exists_but_runtime_ray_missed_world_collision",
        )

    def test_wp991_changes_no_behavior_or_hardware_target(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["production_change_adopted"])
        self.assertFalse(finding["production_fix_justified"])
        self.assertFalse(self.report["scope"]["new_rpcs3_run"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp991_hardware_package_created"])
        self.assertFalse(hardware["wp991_hardware_test_requested"])
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955_v1.84",
        )

    def test_full_audit_selects_runtime_wp992_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-992")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-992")


if __name__ == "__main__":
    unittest.main()
