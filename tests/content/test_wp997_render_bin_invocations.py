from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp997RenderBinInvocationsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp997-render-bin-invocations-rpcs3-0001/render-bin-invocations-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp997-render-bin-invocation-census.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp997-owned-goty-render-bin-invocations-rpcs3-v1/result.json").read_text(encoding="utf-8"))
        cls.audit = json.loads((ROOT / "reports/dependencies/wp997-product-requirements-audit.json").read_text(encoding="utf-8"))
        cls.source = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 13)
        self.assertEqual(self.verification["checks_total"], 13)
        self.assertEqual(self.verification["classification"], "three_sky_leaves_reach_root_callback_and_all_fail_bridge_extraction")

    def test_sky_enters_same_root_callback(self) -> None:
        invocations = self.verification["invocations"]
        self.assertEqual(invocations["records"], 3478)
        self.assertEqual(invocations["root_bin_counts"], {"0": 3478})
        self.assertEqual(invocations["first_sky_sequence"], 149)
        self.assertEqual(invocations["child_sky_bin"], 1)
        self.assertEqual(invocations["child_sky_callback_self"], 1)

    def test_all_three_sky_leaves_fail_before_emission(self) -> None:
        invocations = self.verification["invocations"]
        self.assertEqual(invocations["with_sky"], 3330)
        self.assertEqual(invocations["sky_leaves_per_invocation"], 3)
        self.assertEqual(invocations["sky_rejected_per_invocation"], 3)
        self.assertEqual(invocations["sky_draws_per_invocation"], 0)

    def test_release_and_hardware_boundaries(self) -> None:
        self.assertIn("wp997-render-bin-invocations.enabled", self.source)
        self.assertFalse(self.stage["rendering_behavior_changed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_boundary"]["wp997_hardware_package_created"])

    def test_audit_selects_rejection_reason_trace_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-998")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-998")


if __name__ == "__main__":
    unittest.main()
