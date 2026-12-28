import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1081-ps3-office-scene-cache-reclaim.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1081.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-scene-cache-reclaim-rpcs3-wp1081.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_scene_cache_reclaim_wp1081.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1081-owned-goty-office-scene-cache-reclaim-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1081-office-scene-cache-reclaim.json"
RUNTIME_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1081-owned-goty-office-scene-cache-reclaim-rpcs3-{index:04d}/result.json"
    for index in range(1, 5)
)


class Wp1081SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_overlay_is_exact_ps3_only_and_post_load(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "7531b5a14eaeca63ab37adc6da65b157712817f617ed9bb01c7bca42b49ef4b7",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("navigatorUpdateGuard.reset();", self.overlay)
        self.assertIn("OPENMW_PS3_WP1081_OFFICE_SCENE_CACHE_RECLAIM", self.overlay)

    def test_probe_clears_only_scene_manager_cache(self) -> None:
        self.assertIn("getSceneManager()->clearCache()", self.overlay)
        self.assertNotIn("getResourceSystem()->clearCache()", self.overlay)
        self.assertIn("scene_cache_only=1 all_resource_managers_cleared=0", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "b40d634317e84f546fe15ac046d56163168a73a9ccb1c5c7d7db217b6a1a43bb",
            self.packager,
        )
        self.assertIn(
            "09f4056d8125a68cb3fb04fa3354dd0471ac61e34f8ca32b2fbc395b841bffd6",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "cd5cd850eb33161a2355b5d783f9550ced1baac26911816459dd6a0580f80d07",
        )

    def test_stager_preserves_content_and_cache_contract(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"live_clone_template_refs_preserved": True', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)
        self.assertIn('"actor_appearance_or_equipment_suppressed": False', self.stager)

    def test_runner_requires_exact_trace_and_keeps_product_gate_open(self) -> None:
        self.assertIn("$matches.Count -eq 1", self.runner)
        self.assertIn("wp1081_single_player_product_gate_passed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)

    def test_layered_routes_accept_exact_wp1081_image(self) -> None:
        expected = "09f4056d8125a68cb3fb04fa3354dd0471ac61e34f8ca32b2fbc395b841bffd6"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1081Stage", text, name)
            self.assertIn(expected, text, name)
            self.assertIn("[string](Get-Content -LiteralPath $ttyPath -Raw)", text, name)

    def test_report_binds_all_runtime_results(self) -> None:
        entries = self.report["excluded_compile_only_runs"] + self.report["runtime_observations"]
        for entry, result in zip(entries, RUNTIME_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
        self.assertFalse(self.report["runtime_observations"][1]["llvm_compilation_observed"])
        self.assertTrue(self.report["runtime_observations"][1]["route_preserved"])
        self.assertEqual(self.report["runtime_observations"][1]["reclaim_trace_count"], 0)

    def test_decision_rejects_late_boundary_without_completion_claim(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["post_cell_insertion_boundary_rejected"])
        self.assertTrue(decision["failure_occurs_during_destination_insertion"])
        self.assertTrue(decision["move_reclaim_earlier_after_required_office_npcs"])
        self.assertFalse(decision["runtime_memory_failure_repaired"])
        self.assertFalse(decision["hardware_package_created"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
