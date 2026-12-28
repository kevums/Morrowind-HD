from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp993ShipwreckCompoundChildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp993-compound-child-rpcs3-0001/"
                "compound-child-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/content/wp993-shipwreck-compound-child-trace.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/"
                "wp993-owned-goty-compound-child-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp993-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.adr = (
            ROOT / "docs/adr/0172-isolate-loaded-shipwreck-compound-tree-miss.md"
        ).read_text(encoding="utf-8")

    def test_formal_runtime_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 12)
        self.assertEqual(self.verification["checks_total"], 12)
        self.assertTrue(all(self.verification["checks"].values()))
        self.assertEqual(self.verification["trace_records"], 29)

    def test_loaded_children_match_owner_geometry(self) -> None:
        summary = self.verification["summary"]
        self.assertEqual(summary["children"], 22)
        self.assertEqual(summary["triangles_full"], 530)
        self.assertEqual(summary["dynamic_tree"], 1)
        comparison = self.verification["selected_static_comparison"]
        self.assertLess(comparison["local_max_absolute_error"], 0.000031)
        self.assertLess(comparison["world_max_absolute_error"], 0.000031)
        self.assertTrue(self.report["loaded_compound"]["owner_mapping_exact"])

    def test_short_ray_candidate_contract_excludes_lower_full_trace_hit(self) -> None:
        self.assertEqual(self.verification["candidate_keys"], [[211, 14], [233, 51]])
        self.assertEqual(
            self.verification["candidate_keys"],
            self.verification["wp991_short_ray_candidate_keys"],
        )
        lower = self.verification["wp991_full_trace_candidate_below_short_end"]
        self.assertEqual(lower["key"], [233, 16])
        self.assertLess(lower["intersection_z"], lower["short_ray_end_z"])

    def test_direct_children_hit_while_wp992_compound_misses(self) -> None:
        self.assertEqual(self.verification["summary"]["direct_down_hits"], 2)
        self.assertEqual(self.verification["summary"]["direct_up_hits"], 2)
        hit_children = [child for child in self.verification["children"] if child["down_hit"]]
        self.assertEqual([child["expected_block"] for child in hit_children], [211, 233])
        self.assertEqual(
            self.verification["classification"],
            "compound_dynamic_tree_misses_directly_hittable_children",
        )
        self.assertIn("compound dynamic-tree traversal", self.adr)

    def test_wp993_is_observation_only(self) -> None:
        self.assertEqual(self.stage["work_package"], "WP-993")
        self.assertFalse(self.stage["compound_child_mutates_production_state"])
        self.assertFalse(self.verification["production_behavior_changed"])
        self.assertEqual(
            self.verification["movement_solver"]["result"],
            [132578.84375, 37549.382812, -83.133606],
        )
        self.assertFalse(self.report["finding"]["production_fix_applied"])

    def test_full_audit_selects_wp994_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-994")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-994")
        self.assertFalse(self.report["hardware_boundary"]["wp993_hardware_package_created"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
