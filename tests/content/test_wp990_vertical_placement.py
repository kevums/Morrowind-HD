from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp990VerticalPlacementTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp990-vertical-placement-rpcs3-0001/"
                "vertical-placement-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp990-vertical-placement-trace.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp990-owned-goty-vertical-placement-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp990-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0169-trace-immediate-owner-shipwreck-vertical-adjustment.md"
        ).read_text(encoding="utf-8")
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp990-ps3-vertical-placement-trace.patch"
        ).read_text(encoding="utf-8")

    def test_formal_runtime_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(self.verification["trace_records"], 124)

    def test_forced_adjustment_loses_owner_destination_z_immediately(self) -> None:
        adjust = self.verification["adjust"]
        self.assertEqual(adjust["initial"], [132578.84375, 37549.382812, 403.359528])
        self.assertAlmostEqual(adjust["raised_z"], 423.359528, places=5)
        self.assertAlmostEqual(adjust["final_z"], -83.133606, places=5)
        self.assertAlmostEqual(adjust["initial_to_final_z"], -486.493134, places=5)
        self.assertEqual(
            self.verification["classification"],
            "immediate_forced_adjust_position_change",
        )

    def test_identifying_ray_hits_terrain_while_shipwreck_shape_exists(self) -> None:
        ray = self.verification["identifying_ray"]
        self.assertTrue(ray["hit"])
        self.assertEqual(ray["hit_id"], "none")
        self.assertEqual(ray["collision_group"], 8)
        self.assertAlmostEqual(ray["hit_position"][2], -107.746094, places=5)
        shipwreck = self.verification["shipwreck_collision"]
        self.assertGreaterEqual(shipwreck["valid_owner_insertions"], 1)
        self.assertTrue(shipwreck["destination_inside_aabb_xy"])
        self.assertTrue(shipwreck["destination_inside_aabb_z"])

    def test_post_transition_window_rejects_a_later_fall(self) -> None:
        updates = self.verification["updates"]
        self.assertEqual(updates["records"], 120)
        self.assertEqual(updates["last_update"], 512)
        self.assertEqual(updates["on_ground_records"], 120)
        self.assertIsNone(updates["first_downward_update"])
        self.assertAlmostEqual(updates["camera_z_first"], 41.571609, places=5)
        self.assertIn("There is no later downward transition", self.adr)

    def test_diagnostic_is_release_disabled_and_observation_only(self) -> None:
        self.assertIn("wp990-vertical-placement-trace.enabled", self.overlay)
        self.assertIn("traceStart", self.overlay)
        self.assertFalse(self.report["scope"]["release_runtime_behavior_changed"])
        self.assertFalse(self.report["finding"]["production_change_adopted"])
        self.assertFalse(self.report["finding"]["production_fix_justified"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])

    def test_stage_is_exact_owner_only_and_excludes_prior_causal_sentinels(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-990")
        self.assertEqual(
            self.stage["eboot_sha256"],
            "c9c898b370f301049662bda48f3d086480b228d8829ed066139dd79831e699bf",
        )
        self.assertTrue(self.stage["owner_content_linked_not_copied"])
        self.assertTrue(self.stage["payload_manifest_excludes_game_content"])
        self.assertFalse(
            any(
                sentinel.startswith(("wp981-", "wp982-", "wp983-", "wp984-", "wp985-", "wp986-", "wp987-"))
                for sentinel in self.stage["enabled_sentinels"]
            )
        )

    def test_full_audit_selects_static_wp991_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-991")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-991")
        hardware = self.report["hardware_boundary"]
        self.assertFalse(hardware["wp990_hardware_package_created"])
        self.assertFalse(hardware["wp990_hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
