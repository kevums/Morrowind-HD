import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1077-ps3-office-npc-animation-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1077.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-npc-animation-heap-rpcs3-wp1077.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_npc_animation_heap_wp1077.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1077-owned-goty-office-insert-npc-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1077-office-npc-animation-heap.json"
EXCLUDED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1077-owned-goty-office-npc-animation-heap-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1077-owned-goty-office-npc-animation-heap-rpcs3-{index:04d}/result.json"
    for index in (3, 4)
)


class Wp1077SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "be07a6e5bcdba2fb65d2081d8470a41c067fe7aaf058873d7fca825040f12219",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1077_OFFICE_NPC_ANIMATION_HEAP", self.overlay)

    def test_trace_is_scoped_to_the_office_and_three_actors(self) -> None:
        self.assertIn('!= "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)

    def test_trace_brackets_constructor_and_normal_layers(self) -> None:
        for layer in (
            "constructor_total",
            "animation_time_sources",
            "light_list_callback",
            "container_store_lookup",
            "hidden_item_lights",
            "remove_effects",
            "npc_record",
            "head_animation_time",
            "weapon_animation_time",
            "part_slots",
            "sound_slots",
            "update_npc_base",
        ):
            self.assertIn(f'"before", "{layer}"', self.overlay)
            self.assertIn(f'"after", "{layer}"', self.overlay)
        self.assertNotIn("placement", self.overlay.lower())

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "df52fb4431cac65d7c608c1f38b069bcc8298f09ce0723c83b619a12d6bbd65d",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1077_OFFICE_NPC_ANIMATION_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_408_793', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_npc_animation_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "353d8b796821b73a05affdc24623899e44d0d6eed6f6ef5444d79b8754bc4ed1",
        )
        self.assertIn(
            "ea0d7d573a13a0e6ce4ea8efd495cf35ef73a14ed718163d6436f33a4adf9829",
            self.runner,
        )
        self.assertIn("wp1077_update_npc_base_used_delta_total", self.runner)

    def test_layered_route_accepts_only_the_exact_wp1077_image(self) -> None:
        expected = "ea0d7d573a13a0e6ce4ea8efd495cf35ef73a14ed718163d6436f33a4adf9829"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1077Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_runtime_and_claim_boundaries(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for entry, result in zip(report["excluded_runtime_attempts"], EXCLUDED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertFalse(entry["accepted_for_decision"])
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
            self.assertGreater(entry["update_npc_base_fraction_of_constructor_used_delta"], 0.999)
        self.assertTrue(report["decision"]["update_npc_base_is_dominant_owner"])
        self.assertTrue(report["decision"]["decompose_update_npc_base_next"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
