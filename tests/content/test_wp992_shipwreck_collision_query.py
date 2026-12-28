from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp992ShipwreckCollisionQueryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp992-collision-query-rpcs3-0001/"
                "collision-query-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp992-shipwreck-collision-query-trace.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp992-owned-goty-collision-query-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp992-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0171-trace-runtime-shipwreck-narrowphase-before-repair.md"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT
            / "overlays/openmw-0.51.0/"
            "wp992-ps3-shipwreck-collision-query-trace.patch"
        ).read_text(encoding="utf-8")

    def test_formal_runtime_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(self.verification["trace_records"], 9)

    def test_runtime_proxy_and_filter_state_are_valid(self) -> None:
        proxy = self.verification["proxy"]
        self.assertTrue(proxy["target"])
        self.assertTrue(proxy["shape"])
        self.assertTrue(proxy["proxy"])
        self.assertEqual(proxy["world_index"], 3)
        self.assertEqual(proxy["group"], 1)
        self.assertEqual(proxy["mask"], 28)
        self.assertTrue(proxy["compound"])
        self.assertEqual(proxy["children"], 22)
        self.assertEqual(proxy["wp990_aabb_max_absolute_error"], 0.0)

    def test_direct_rays_miss_in_both_directions(self) -> None:
        rays = self.verification["rays"]
        self.assertFalse(rays["direct_target_down"]["hit"])
        self.assertFalse(rays["direct_target_up"]["hit"])
        self.assertFalse(rays["global_world_short"]["hit"])
        self.assertFalse(rays["global_all_short"]["hit"])
        self.assertIsNone(rays["direct_target_down"]["hit_position"])
        self.assertAlmostEqual(rays["global_world_full"]["hit_position"][2], -107.746094)
        self.assertIn("rejects one-sided triangle winding", self.adr)

    def test_direct_actor_sweep_misses_while_global_sweep_hits_terrain(self) -> None:
        sweeps = self.verification["sweeps"]
        self.assertFalse(sweeps["direct_target_actor"]["hit"])
        self.assertTrue(sweeps["global_actor"]["hit"])
        self.assertEqual(sweeps["global_actor"]["hit_group"], 8)
        self.assertEqual(
            self.verification["classification"],
            "direct_shipwreck_ray_and_actor_sweep_narrowphase_miss",
        )

    def test_movement_solver_reproduces_wp990_terrain_result(self) -> None:
        solver = self.verification["movement_solver"]
        self.assertEqual(solver["input"], [132578.84375, 37549.382812, 423.359528])
        self.assertEqual(solver["result"], [132578.84375, 37549.382812, -83.133606])
        self.assertFalse(self.report["finding"]["production_fix_justified"])
        self.assertTrue(
            self.report["finding"]["runtime_loaded_compound_child_or_triangle_representation_open"]
        )

    def test_stage_is_owner_only_and_observation_only(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-992")
        self.assertEqual(
            self.stage["eboot_sha256"],
            "61204d8bb945012ada71c2918807d915486ed73d63bcb1f0bfe934a499b0f6b4",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(self.stage["collision_query_mutates_production_state"])
        self.assertIn("wp992-collision-query-trace.enabled", self.overlay)
        self.assertNotIn("wp990-vertical-placement-trace.enabled", self.stage["enabled_sentinels"])

    def test_full_audit_selects_wp993_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-993")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-993")
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp992_hardware_package_created"])
        self.assertFalse(hardware["wp992_hardware_test_requested"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
