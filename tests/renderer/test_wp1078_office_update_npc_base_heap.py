import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1078-ps3-office-update-npc-base-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1078.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-update-npc-base-heap-rpcs3-wp1078.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_update_npc_base_heap_wp1078.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1078-owned-goty-office-insert-npc-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1078-office-update-npc-base-heap.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1078-owned-goty-office-update-npc-base-heap-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)


class Wp1078SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "bff49e236919125dc1f6cc91bf150192a16518e670da4c6ccaf16db6db71a7cf",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1078_OFFICE_UPDATE_NPC_BASE_HEAP", self.overlay)

    def test_trace_is_scoped_to_the_office_and_three_actors(self) -> None:
        self.assertIn('!= "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)

    def test_trace_brackets_total_and_ordered_layers(self) -> None:
        for layer in (
            "update_npc_base_total",
            "anim_sources_clear",
            "parts_remove",
            "actor_records",
            "head_hair_paths",
            "vampire_head",
            "skeleton_paths",
            "object_root",
            "update_parts",
            "base_anim_source",
            "default_anim_source",
            "custom_anim_source",
            "argonian_anim_source",
            "first_person_setup",
            "weapon_time",
        ):
            self.assertIn(f'"before", "{layer}"', self.overlay)
            self.assertIn(f'"after", "{layer}"', self.overlay)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "7c9eab0efafa811df71a4e4c09d80fa1ad99b1a005cc1f7339f6bc2195d0b197",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1078_OFFICE_UPDATE_NPC_BASE_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_408_481', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_update_npc_base_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "a78f5c71be5b44317dd0e50b48711539b2951afc3eecc43f81c84af2b9cc2605",
        )
        self.assertIn(
            "76caee515fcfc5f4133c49f8d2c6aef0d6ee00317c014ed2b89dd42e2c4e6ab6",
            self.runner,
        )
        self.assertIn("wp1078_update_parts_used_delta_total", self.runner)
        self.assertIn("wp1078_base_anim_source_used_delta_total", self.runner)

    def test_layered_route_accepts_only_the_exact_wp1078_image(self) -> None:
        expected = "76caee515fcfc5f4133c49f8d2c6aef0d6ee00317c014ed2b89dd42e2c4e6ab6"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1078Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_runtime_and_claim_boundaries(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
        self.assertTrue(report["decision"]["update_parts_is_co_dominant_owner"])
        self.assertTrue(report["decision"]["base_anim_source_is_co_dominant_owner"])
        self.assertTrue(report["decision"]["decompose_update_parts_first"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
