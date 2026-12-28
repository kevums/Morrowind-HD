import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1075-ps3-office-actor-substage-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1075.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-actor-substage-heap-rpcs3-wp1075.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_actor_substage_heap_wp1075.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1075-owned-goty-office-actor-substage-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1075-office-actor-substage-heap.json"
ACCEPTED_RESULTS = (
    ROOT / "reports/runtime/wp1075-owned-goty-office-actor-substage-heap-rpcs3-0003/result.json",
    ROOT / "reports/runtime/wp1075-owned-goty-office-actor-substage-heap-rpcs3-0004/result.json",
)


class Wp1075SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "3f42caeb47af2ecb7349132c760e9d8db2ba228173cc79c423c19454090a2da8",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1075_OFFICE_ACTOR_HEAP", self.overlay)

    def test_trace_is_scoped_to_the_office_and_three_actors(self) -> None:
        self.assertIn('== "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)

    def test_trace_brackets_existing_scene_substages(self) -> None:
        for substage in (
            "rendering_insertion",
            "mechanics_registration",
            "ripple_emitter",
            "looping_particles",
            "physics_insertion",
            "lua_notification",
        ):
            self.assertIn(f'"before", "{substage}"', self.overlay)
            self.assertIn(f'"after", "{substage}"', self.overlay)
        self.assertNotIn("continue;", self.overlay)
        self.assertNotIn("stable_sort", self.overlay)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "c171e090d2e7dcf89a5064415e3c59e963846d2d726009023c66446b88c68605",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1075_OFFICE_ACTOR_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_407_136', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_actor_insertion_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "79eb28c8c5524adfe0f08e46121e2b5b72fba9b4d2fea8459322d1f197dd8b7e",
        )
        self.assertIn(
            "fdb27b1b8a40d41ad365bcceaee41d5855d0fb7aca97d78111d01e36d1002a1f",
            self.runner,
        )
        self.assertIn("wp1075_rendering_used_delta_total", self.runner)

    def test_layered_route_accepts_only_the_exact_wp1075_image(self) -> None:
        expected = "fdb27b1b8a40d41ad365bcceaee41d5855d0fb7aca97d78111d01e36d1002a1f"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1075Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_accepted_runtime_and_claim_boundaries(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
        self.assertTrue(report["decision"]["rendering_insertion_is_dominant_owner"])
        self.assertTrue(report["decision"]["decompose_objects_insert_npc_next"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
