from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp998SkyRejectionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp998-sky-rejections-rpcs3-0001/sky-rejections-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp998-sky-bridge-rejection-reasons.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp998-owned-goty-sky-rejections-rpcs3-v1/result.json").read_text(encoding="utf-8"))
        cls.audit = json.loads((ROOT / "reports/dependencies/wp998-product-requirements-audit.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 13)
        self.assertEqual(self.verification["checks_total"], 13)
        self.assertEqual(self.verification["classification"], "one_sky_leaf_missing_texcoords_two_sky_leaves_require_blending")

    def test_ordered_reason_triplet_is_stable(self) -> None:
        rejection = self.verification["rejections"]
        self.assertEqual(rejection["records"], 2145)
        self.assertEqual(rejection["ordered_reason_values"], [13, 20, 20])
        self.assertEqual(rejection["ordered_reason_names"], ["MissingTexCoords", "BlendingEnabled", "BlendingEnabled"])
        self.assertEqual(rejection["stable_records"], 2145)
        self.assertEqual(rejection["sky_draws"], 0)

    def test_release_and_hardware_boundaries(self) -> None:
        self.assertFalse(self.stage["rendering_behavior_changed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp998_hardware_package_created"])

    def test_audit_selects_comprehensive_leaf_contract_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-999")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-999")


if __name__ == "__main__":
    unittest.main()
