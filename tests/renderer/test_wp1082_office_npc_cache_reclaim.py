import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1082-ps3-office-npc-cache-reclaim.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1082.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-npc-cache-reclaim-rpcs3-wp1082.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_npc_cache_reclaim_wp1082.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1082-owned-goty-office-npc-cache-reclaim-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1082-office-npc-cache-reclaim.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1082-owned-goty-office-npc-cache-reclaim-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)


class Wp1082SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "777330c8ccc62ca4daa9b1e26a04f771c5a0e325720c5728dd4e7791e6be9901",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1082_OFFICE_NPC_CACHE_RECLAIM", self.overlay)

    def test_boundary_is_exact_third_required_office_npc(self) -> None:
        self.assertIn('getNameId() == "Seyda Neen, Census and Excise Office"', self.overlay)
        self.assertIn('stringId->getValue() == "chargen class"', self.overlay)
        self.assertIn("updateNpcBase();", self.overlay)

    def test_only_scene_cache_is_cleared_and_clone_refs_are_preserved(self) -> None:
        self.assertIn("getSceneManager()->clearCache()", self.overlay)
        self.assertNotIn("getResourceSystem()->clearCache()", self.overlay)
        self.assertIn("live_clone_template_refs_preserved=1", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "4dec7460d42ad92ebfa92e846b82deebecea2c9070ff6b6c94e0d7a1e716e87f",
            self.packager,
        )
        self.assertIn(
            "cd2b55ee57218685804ee0a4b195c46c8e0cd94ea669d0b32d45750e67ee6188",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "4f3cc66cb2e389543e5fe05ff0f299572a5d6af0e2a0ba513152bb25ec82ed6b",
        )

    def test_stager_preserves_content_and_cache_contract(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"live_clone_template_refs_preserved": True', self.stager)
        self.assertIn('"actor_appearance_or_equipment_suppressed": False', self.stager)

    def test_layered_routes_accept_exact_wp1082_image(self) -> None:
        expected = "cd2b55ee57218685804ee0a4b195c46c8e0cd94ea669d0b32d45750e67ee6188"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1082Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_both_accepted_measurements(self) -> None:
        for entry, result in zip(self.report["accepted_measurements"], ACCEPTED_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
            self.assertEqual(entry["trace_count"], 1)
            self.assertEqual(entry["heap_used_reclaimed_bytes"],
                observed["wp1082_before_heap_used"] - observed["wp1082_after_clear_heap_used"])
            self.assertEqual(entry["system_bytes_released"], 0)
            self.assertEqual(entry["terminal_fatal_lines"], 0)
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_decision_retains_small_gain_without_completion_claim(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["retain_early_scene_cache_reclaim"])
        self.assertTrue(decision["allocator_margin_gain_is_stable"])
        self.assertTrue(decision["live_template_refs_are_dominant_remaining_owner"])
        self.assertTrue(decision["remove_only_redundant_whole_template_ref_next"])
        self.assertFalse(decision["runtime_memory_failure_repaired"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
