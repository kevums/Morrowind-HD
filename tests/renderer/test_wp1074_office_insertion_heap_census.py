import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1074-ps3-office-insertion-heap-census.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1074.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-insertion-heap-census-rpcs3-wp1074.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_insertion_heap_census_wp1074.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/"
    "wp1074-owned-goty-office-insertion-heap-census-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1074-office-insertion-heap-census.json"
COLD_RESULT = ROOT / (
    "reports/runtime/wp1074-owned-goty-office-insertion-heap-census-rpcs3-0001/result.json"
)
WARM_RESULT = ROOT / (
    "reports/runtime/wp1074-owned-goty-office-insertion-heap-census-rpcs3-0002/result.json"
)


class Wp1074SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "76210d9604660b184f09b1343db9e6d85764073d79572812de48d9e2ddbc64c9",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1074_OFFICE_INSERT_HEAP", self.overlay)

    def test_trace_is_scoped_to_the_census_office(self) -> None:
        self.assertIn("!mCell.isExterior()", self.overlay)
        self.assertIn('== "Seyda Neen, Census and Excise Office"', self.overlay)
        self.assertIn("if (reportOfficeInsertionHeap)", self.overlay)

    def test_trace_brackets_existing_insertion_without_reordering(self) -> None:
        begin = self.overlay.index('reportPs3SceneInsertMemory(pass, sequence, "begin", ptr)')
        outcome = self.overlay.index("reportPs3SceneInsertMemory(pass, sequence, event, ptr)")
        self.assertLess(begin, outcome)
        self.assertNotIn("stable_sort", self.overlay)
        self.assertNotIn("mToInsert.erase", self.overlay)
        self.assertNotIn("continue;", self.overlay)

    def test_trace_exposes_fragmentation_metrics(self) -> None:
        self.assertIn("heap.arena", self.overlay)
        self.assertIn("heap.uordblks", self.overlay)
        self.assertIn("heap.fordblks", self.overlay)
        self.assertIn("heap.keepcost", self.overlay)
        self.assertIn("heap.ordblks", self.overlay)
        self.assertIn("system_available=%u", self.overlay)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "a198fb84eef31e33d4f0aa2f66269f2f1ec228f920053dfe15ec97a1b1746b83",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1074_OFFICE_INSERT_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_406_488', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_insertion_order_changed": False', self.stager)
        self.assertIn('"office_objects_suppressed": False', self.stager)
        self.assertIn('"physical_hardware_target": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "ca4dc9f9651fe8da321fb987524032e8692ab7ce43f8eac36792172f42a966e2",
        )
        self.assertIn(
            "c946589a7eb2e10f593a07b3c7c7ea4cb2eea68c9c0ca39afb612be94f0c5050",
            self.runner,
        )
        self.assertIn("wp1074_first_exception_top_to_free_ratio", self.runner)

    def test_layered_route_accepts_only_the_exact_wp1074_image(self) -> None:
        expected = "c946589a7eb2e10f593a07b3c7c7ea4cb2eea68c9c0ca39afb612be94f0c5050"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1074Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_the_accepted_runtime_evidence(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertEqual(
            report["accepted_cold_measurement"]["result_sha256"],
            hashlib.sha256(COLD_RESULT.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            report["accepted_warm_measurement"]["result_sha256"],
            hashlib.sha256(WARM_RESULT.read_bytes()).hexdigest(),
        )
        self.assertTrue(report["finding"]["true_footprint_exhaustion_confirmed"])
        self.assertTrue(report["finding"]["fragmentation_only_hypothesis_rejected"])
        self.assertEqual(report["finding"]["largest_object"], "chargen door guard")
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["decision"]["suppress_office_actors"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
