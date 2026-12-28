from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = (
    ROOT / "reports/runtime/wp973-unmatched-orthographic-guard-rpcs3-0001"
)


class Wp973UnmatchedOrthographicGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT
            / "tools/stage_owned_goty_unmatched_orthographic_guard_rpcs3_wp973.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT
            / "tools/verify_owned_goty_unmatched_orthographic_guard_rpcs3_wp973.py"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp973-owned-goty-unmatched-orthographic-guard-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.formal = json.loads(
            (EVIDENCE / "unmatched-orthographic-guard-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (
                ROOT / "reports/content/wp973-unmatched-orthographic-guard.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT
                / "reports/dependencies/wp973-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0152-disprove-unmatched-orthographic-worldlit-causality.md"
        ).read_text(encoding="utf-8")

    def test_owner_stage_is_hash_pinned_and_rpcs3_only(self) -> None:
        for token in (
            "wp973-unmatched-orthographic-guard-nativepack-v1/EBOOT.BIN",
            "8ce055958fbc4c65eccf6c99c45042443ae552d42540ae5a2e93bd6b17b3dec3",
            "1810e7df0d58c504b504fbf88d719eefa0267fc47dd0ee53635e05716ee6e247",
            "orthographic_guard_unique_decision_limit",
            "perspective_worldlit_retained",
        ):
            self.assertIn(token, self.stager)
        self.assertEqual(self.stage["work_package"], "WP-973")
        self.assertIn(
            "wp973-unmatched-orthographic-worldlit-guard.enabled",
            self.stage["enabled_sentinels"],
        )
        self.assertTrue(self.stage["terrain_blend_selected_submission_enabled"])
        self.assertFalse(self.stage["release_default"])
        self.assertFalse(self.stage["physical_ps3_evidence"])
        self.assertIn("'WP-973'", self.runner)

    def test_guard_is_release_disabled_and_matches_only_exact_contract(self) -> None:
        for token in (
            "Wp973UnmatchedOrthographicGuardSentinelPath",
            "wp973UnmatchedOrthographicGuardEnabled()",
            "(wp972Enabled || wp973Enabled)",
            "wp973Enabled && !perspective && !cascadeMatched",
            "draw.shadowBindingCount == 0",
            "cascadeMatched, false, false, false, true",
            "OPENMW_PS3_WP973_ORTHOGRAPHIC_GUARD",
            "MaximumUniqueDecisions = 128",
        ):
            self.assertIn(token, self.bridge)
        self.assertIn("if (wp973Enabled && submitted)", self.bridge)

    def test_formal_causal_ab_passes(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(self.formal["guard_records"], 128)
        self.assertEqual(self.formal["suppressed_records"], 121)
        self.assertEqual(self.formal["retained_records"], 7)
        self.assertEqual(self.formal["ordinary_records"], 128)
        self.assertEqual(self.formal["bridge_records"], 128)
        self.assertEqual(self.formal["rsx_records"], 128)
        self.assertEqual(self.formal["frame_graph_records"], 0)
        self.assertEqual(self.formal["backend_shadow_records"], 0)
        self.assertFalse(self.formal["causal_candidate_supported"])

    def test_frame_comparison_preserves_malformed_silhouette(self) -> None:
        comparison = self.formal["frame_comparison"]
        self.assertEqual(comparison["pixel_count"], 921600)
        self.assertEqual(comparison["silhouette_pixels"], 659072)
        self.assertEqual(comparison["silhouette_different_pixels"], 0)
        self.assertEqual(comparison["cream_to_gray_pixels"], 260249)
        self.assertEqual(comparison["different_pixels"], 595755)
        self.assertFalse(self.formal["correct_exterior_rendering_claimed"])

    def test_report_rejects_production_suppression(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["guard_executed_exact_candidate_contract"])
        self.assertFalse(finding["orthographic_worldlit_causes_detached_geometry"])
        self.assertFalse(finding["malformed_silhouette_repaired"])
        self.assertFalse(finding["wp972_causal_candidate_supported"])
        self.assertFalse(finding["production_suppression_adopted"])
        self.assertIn("must not become production behavior", self.adr)

    def test_physical_and_tes3mp_gates_remain_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_world"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp973_hardware_package_created"])
        self.assertFalse(hardware["wp973_hardware_test_requested"])
        self.assertFalse(self.formal["physical_ps3_evidence"])
        self.assertIn("RPCS3 is implementation evidence only", self.adr)

    def test_full_audit_selects_wp974_terrain_census(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-974")
        self.assertIn(
            "terrain-blend permutations", self.audit["next_work"]["objective"]
        )
        self.assertEqual(self.report["next_work"]["work_package"], "WP-974")


if __name__ == "__main__":
    unittest.main()
