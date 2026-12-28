import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1083-ps3-office-template-handle-reclaim.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1083.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-template-handle-reclaim-rpcs3-wp1083.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_template_handle_reclaim_wp1083.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1083-owned-goty-office-template-handle-reclaim-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1083-office-template-handle-reclaim.json"
RUNTIME_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1083-owned-goty-office-template-handle-reclaim-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)


class Wp1083SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_overlay_is_exact_ps3_diagnostic(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "7ca16d394631e181a844a16219d0a82b18d366978ad073a2475ca2f5f59b9933",
        )
        self.assertIn("OPENMW_PS3_WP1083_RIG_TEMPLATE_POLICY", self.overlay)
        self.assertIn("whole_template_handle_ref=0", self.overlay)
        self.assertIn("#else", self.overlay)

    def test_cache_reclaim_keeps_live_clone_ownership(self) -> None:
        self.assertIn("getSceneManager()->clearCache()", self.overlay)
        self.assertIn("per_clone_template_refs_preserved=1", self.overlay)
        self.assertNotIn("getResourceSystem()->clearCache()", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "bc9b7ab0b41252f2a8cb0efccecf4bf22b0c080251a9fa8896300a8283f72e5b",
            self.packager,
        )
        self.assertIn(
            "aa5e2284e9b53dcb525f1b50329dfdeeed458648b7ec61b22597a3225acd00db",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "264123e0d478e45a555a4bcbceee63c0ca4d4fde4c851f85aa4d4dbc424aba03",
        )

    def test_stager_preserves_content_and_capacity(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"actor_appearance_or_equipment_suppressed": False', self.stager)

    def test_layered_routes_accept_exact_wp1083_image(self) -> None:
        expected = "aa5e2284e9b53dcb525f1b50329dfdeeed458648b7ec61b22597a3225acd00db"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1083Stage", text, name)
            self.assertIn(expected, text, name)

    def test_both_runs_prove_single_clone_handle_invariant(self) -> None:
        for entry, result in zip(self.report["runtime_observations"], RUNTIME_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertEqual(entry["policy_trace_count"], 48)
            self.assertEqual(entry["cloned_node_total"], 48)
            self.assertEqual(entry["multi_node_handle_count"], 0)
            self.assertEqual(observed["wp1083_rig_policy_trace_count"], 48)
            self.assertEqual(observed["wp1083_rig_policy_cloned_nodes_total"], 48)
            self.assertEqual(observed["wp1083_rig_policy_multi_node_handle_count"], 0)

    def test_reclaim_is_only_the_retained_wp1082_cache_gain(self) -> None:
        for entry, result in zip(self.report["runtime_observations"], RUNTIME_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(
                entry["heap_used_reclaimed_bytes"],
                observed["wp1083_before_heap_used"] - observed["wp1083_after_clear_heap_used"],
            )
            self.assertEqual(entry["system_available_before_bytes"], entry["system_available_after_clear_bytes"])
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_decision_rejects_no_op_and_pivots(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["all_observed_handles_had_one_clone"])
        self.assertTrue(decision["whole_template_handle_ref_was_already_destroyed_immediately"])
        self.assertFalse(decision["retain_handle_ref_omission"])
        self.assertTrue(decision["retain_wp1082_early_scene_cache_reclaim"])
        self.assertTrue(decision["decompose_base_anim_source_next"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
