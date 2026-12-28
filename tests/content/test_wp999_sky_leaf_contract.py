from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp999SkyLeafContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp999-sky-leaf-contract-rpcs3-0002/sky-leaf-contract-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp999-comprehensive-sky-leaf-contracts.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp999-owned-goty-sky-leaf-contract-rpcs3-v2/result.json").read_text(encoding="utf-8"))
        cls.audit = json.loads((ROOT / "reports/dependencies/wp999-product-requirements-audit.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 13)
        self.assertEqual(self.verification["checks_total"], 13)
        self.assertEqual(self.verification["classification"], "two_unique_sky_geometries_share_unmapped_alpha_depth_no_write_program")

    def test_contract_covers_program_geometry_texture_and_raster(self) -> None:
        contract = self.verification["leaf_contracts"]
        self.assertEqual(contract["logical_leaves_per_invocation"], 3)
        self.assertEqual(contract["unique_geometries"], 2)
        self.assertEqual(contract["program_status"], "UnknownPermutation")
        self.assertTrue(contract["atmosphere_missing_texcoords"])
        self.assertEqual(contract["blend"], "SRC_ALPHA,ONE_MINUS_SRC_ALPHA")
        self.assertEqual(contract["depth"], "LEQUAL,tested,writes_disabled")

    def test_release_and_hardware_boundaries(self) -> None:
        self.assertFalse(self.stage["rendering_behavior_changed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp999_hardware_package_created"])

    def test_audit_selects_complete_sky_repair_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1000")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1000")


if __name__ == "__main__":
    unittest.main()
