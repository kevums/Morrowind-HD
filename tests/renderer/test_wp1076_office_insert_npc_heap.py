import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1076-ps3-office-insert-npc-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1076.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-insert-npc-heap-rpcs3-wp1076.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_insert_npc_heap_wp1076.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1076-owned-goty-office-insert-npc-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1076-office-insert-npc-heap.json"
EXCLUDED_RESULTS = (
    ROOT / "reports/runtime/wp1076-owned-goty-office-insert-npc-heap-rpcs3-0001/result.json",
    ROOT / "reports/runtime/wp1076-owned-goty-office-insert-npc-heap-rpcs3-0002/result.json",
)
ACCEPTED_RESULTS = (
    ROOT / "reports/runtime/wp1076-owned-goty-office-insert-npc-heap-rpcs3-0003/result.json",
    ROOT / "reports/runtime/wp1076-owned-goty-office-insert-npc-heap-rpcs3-0004/result.json",
)


class Wp1076SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "356f54d5f4fd0d152705ced7621c8e3ad59bf5f7a7373c9a47099713f9f4c3a1",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1076_OFFICE_INSERT_NPC_HEAP", self.overlay)

    def test_trace_is_scoped_to_the_office_and_three_actors(self) -> None:
        self.assertIn('!= "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)

    def test_trace_brackets_existing_insert_npc_substages(self) -> None:
        for substage in (
            "insert_begin",
            "actor_mask",
            "npc_animation_construction",
            "object_map_insertion",
            "inventory_listener",
            "container_listener",
        ):
            self.assertIn(f'"before", "{substage}"', self.overlay)
            self.assertIn(f'"after", "{substage}"', self.overlay)
        self.assertNotIn("continue;", self.overlay)
        self.assertNotIn("stable_sort", self.overlay)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "4aebf3ecabcec854724f184ec8540d8599652422a3830217ed3401e940646bdb",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1076_OFFICE_INSERT_NPC_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_406_464', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_insert_npc_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "716c40abb22994a323f039ec10304a129c8eba32ff6d2dd1d4df2c72acaf8296",
        )
        self.assertIn(
            "9a2ddb7a8a8d0f106cb792da787b13b5bfc0e0ae20b0123ad840bffd0e0a5467",
            self.runner,
        )
        self.assertIn("wp1076_animation_used_delta_total", self.runner)

    def test_layered_route_accepts_only_the_exact_wp1076_image(self) -> None:
        expected = "9a2ddb7a8a8d0f106cb792da787b13b5bfc0e0ae20b0123ad840bffd0e0a5467"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1076Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_runtime_and_claim_boundaries(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for entry, result in zip(report["excluded_runtime_attempts"], EXCLUDED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertFalse(entry["accepted_for_decision"])
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
            self.assertGreater(entry["animation_fraction_of_measured_insert_npc_used_delta"], 0.999)
        self.assertTrue(report["decision"]["npc_animation_construction_is_dominant_owner"])
        self.assertTrue(report["decision"]["decompose_npc_animation_next"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
