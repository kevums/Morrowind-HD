import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1072-ps3-interior-preloader-retirement.patch"
)
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1072.sh"
STAGER = ROOT / "tools/stage_owned_goty_interior_preloader_retirement_wp1072.py"
RUNNER = ROOT / (
    "scripts/run-owned-goty-interior-preloader-retirement-rpcs3-wp1072.ps1"
)
REPORT = ROOT / "reports/renderer/wp1072-interior-preloader-retirement.json"


class Wp1072InteriorPreloaderRetirement(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_preloader_waits_for_every_producer_before_releasing_views(self) -> None:
        method = self.overlay.index("retireForInteriorTransition()")
        wait = self.overlay.index("clearAllTasks();", method)
        views = self.overlay.index("mTerrainViews.clear();", wait)
        self.assertLess(method, wait)
        self.assertLess(wait, views)
        self.assertIn("mTerrainViews.shrink_to_fit();", self.overlay)

    def test_all_preloader_position_owners_are_released(self) -> None:
        self.assertIn("mTerrainPreloadPositions.clear();", self.overlay)
        self.assertIn("mTerrainPreloadPositions.shrink_to_fit();", self.overlay)
        self.assertIn("mLoadedTerrainPositions.clear();", self.overlay)
        self.assertIn("mLoadedTerrainPositions.shrink_to_fit();", self.overlay)
        self.assertIn("mLoadedTerrainTimestamp = 0.0;", self.overlay)

    def test_retirement_occurs_after_unload_and_before_other_cache_clears(self) -> None:
        empty = self.overlay.index("assert(mActiveCells.empty());")
        retire = self.overlay.index("mPreloader->retireForInteriorTransition();")
        native = self.overlay.index("The departed exterior had less than two MiB free")
        self.assertLess(empty, retire)
        self.assertLess(retire, native)

    def test_runtime_trace_measures_heap_and_system_memory(self) -> None:
        self.assertIn("OPENMW_PS3_INTERIOR_PRELOADER_RETIRE", self.overlay)
        self.assertIn("before_used=%d after_used=%d reclaimed_used=%d", self.overlay)
        self.assertIn("before_available=%u after_result=%d", self.overlay)
        self.assertIn("terrain_views=%llu", self.overlay)

    def test_stage_is_single_player_only_and_preserves_world_content(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"lazy_native_resource_cache_storage": False', self.stager)
        self.assertIn('"resource_cache_capacity_reduced": False', self.stager)
        self.assertIn('"world_content_suppressed_for_optimization": False', self.stager)
        self.assertIn('"physical_hardware_target": False', self.stager)

    def test_runner_separates_optimization_from_product_and_hardware(self) -> None:
        self.assertIn("$optimizationGate", self.runner)
        self.assertIn("$singlePlayerProductGate", self.runner)
        self.assertIn("wp1072_physical_ps3_claimed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)
        self.assertIn("wp1072_world_content_suppressed = $false", self.runner)

    def test_packager_requires_exact_raw_image_and_single_player_symbols(self) -> None:
        packager = PACKAGER.read_text(encoding="utf-8")
        expected = "8589107428e923984620d701d58849cceac207d9b4a69518b9db50b8ea6085d3"
        self.assertIn(expected, packager)
        self.assertIn("retireForInteriorTransition()", packager)
        self.assertIn("contains TES3MP session symbols", packager)

    def test_layered_route_accepts_only_the_exact_wp1072_image(self) -> None:
        expected = "f893a8e7e7f874fcfc3b964da5fa2954624dce2284594e3afe2ea62bf9132a75"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1072Stage", text, name)
            self.assertIn(expected, text, name)


class Wp1072RuntimeDecision(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_result_is_rejected_without_completion_claim(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-1072")
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(
            self.report["decision"][
                "retain_preloader_retirement_as_active_optimization"
            ]
        )

    def test_exact_overlay_and_evidence_hashes_are_preserved(self) -> None:
        implementation = self.report["implementation"]
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            implementation["overlay_sha256"],
        )
        for key in ("cold_runtime", "accepted_warm_negative_runtime"):
            runtime = self.report[key]
            evidence = ROOT / runtime["evidence"]
            self.assertEqual(
                hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(),
                runtime["result_sha256"],
            )
            self.assertEqual(
                hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(),
                runtime["tty_sha256"],
            )

    def test_measured_owner_is_too_small_and_warm_office_regressed(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["terrain_views_retired"], 1)
        self.assertEqual(warm["preloader_heap_used_bytes_reclaimed"], 1488)
        self.assertEqual(warm["office_available_delta_vs_wp1068_bytes"], -262_144)
        self.assertFalse(self.report["decision"]["measured_reclaim_material"])

    def test_performance_and_fatal_safety_do_not_close_the_office_gate(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertTrue(warm["performance_gate_passed"])
        self.assertEqual(warm["fatal_lines"], 0)
        self.assertFalse(warm["runtime_safety_gate_passed"])
        self.assertFalse(warm["office_reached"])
        self.assertFalse(warm["class_choice_reached"])

    def test_product_and_hardware_gates_remain_open(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertFalse(warm["single_player_product_gate_passed"])
        self.assertFalse(self.report["hardware"]["package_created"])
        self.assertFalse(self.report["hardware"]["test_requested"])
        self.assertFalse(self.report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
