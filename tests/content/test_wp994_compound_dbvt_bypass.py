from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp994CompoundDbvtBypassTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp994-compound-dbvt-rpcs3-0001/"
                "compound-dbvt-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp994-ps3-nif-compound-dbvt-bypass.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp994-owned-goty-compound-dbvt-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp994-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.overlay = (
            ROOT / "overlays/openmw-0.51.0/wp994-ps3-disable-nif-compound-dbvt.patch"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 13)
        self.assertEqual(self.verification["checks_total"], 13)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(
            self.verification["classification"],
            "ps3_nif_compound_linear_fallback_repairs_shipwreck_queries_and_placement",
        )

    def test_ps3_only_two_site_contract(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn(
            "constexpr bool enableNifCompoundDynamicAabbTree = false;", self.overlay
        )
        self.assertIn(
            "constexpr bool enableNifCompoundDynamicAabbTree = true;", self.overlay
        )
        self.assertEqual(
            self.overlay.count("new btCompoundShape(enableNifCompoundDynamicAabbTree)"),
            3,
        )
        self.assertNotIn("btCollisionWorld.cpp", self.overlay)

    def test_tree_is_disabled_without_geometry_drift(self) -> None:
        compound = self.verification["compound"]
        self.assertEqual(compound["dynamic_tree_before"], 1)
        self.assertEqual(compound["dynamic_tree_after"], 0)
        self.assertEqual(compound["children"], 22)
        self.assertEqual(compound["triangles"], 530)
        self.assertEqual(compound["candidate_keys"], [[211, 14], [233, 51]])
        self.assertLess(compound["world_vertex_max_absolute_error"], 0.000031)

    def test_compound_rays_and_actor_sweeps_hit_shipwreck(self) -> None:
        self.assertTrue(all(ray["hit"] for ray in self.verification["rays"].values()))
        self.assertTrue(
            all(ray["hit_id"] == "ex_de_shipwreck" for ray in self.verification["rays"].values())
        )
        self.assertTrue(all(sweep["hit"] for sweep in self.verification["sweeps"].values()))
        self.assertAlmostEqual(
            self.verification["rays"]["direct_target_down"]["hit_position"][2],
            319.013918,
        )

    def test_production_movement_solver_resolves_to_shipwreck_support(self) -> None:
        self.assertEqual(
            self.verification["movement_solver"]["before"],
            [132578.84375, 37549.382812, -83.133606],
        )
        self.assertEqual(
            self.verification["movement_solver"]["after"],
            [132578.84375, 37549.382812, 331.934204],
        )
        self.assertTrue(self.report["finding"]["production_repair_adopted"])

    def test_stage_and_hardware_boundaries_remain_explicit(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-994")
        self.assertFalse(self.stage["physical_hardware_target"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["finding"]["correct_exterior_rendering_claimed"])
        self.assertFalse(self.report["hardware_boundary"]["wp994_hardware_package_created"])

    def test_full_audit_selects_supported_camera_census_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-995")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-995")


if __name__ == "__main__":
    unittest.main()
