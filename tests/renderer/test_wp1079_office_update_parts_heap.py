import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1079-ps3-office-update-parts-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1079.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-update-parts-heap-rpcs3-wp1079.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_update_parts_heap_wp1079.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1079-owned-goty-office-update-parts-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1079-office-update-parts-heap.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1079-owned-goty-office-update-parts-heap-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)

SLOT_LAYERS = (
    "slot_robe", "slot_skirt", "slot_helmet", "slot_cuirass", "slot_greaves",
    "slot_left_pauldron", "slot_right_pauldron", "slot_boots",
    "slot_left_gauntlet", "slot_right_gauntlet", "slot_shirt", "slot_pants",
    "slot_carried_left", "slot_carried_right",
)
BODY_LAYERS = (
    "body_neck", "body_cuirass", "body_groin", "body_skirt",
    "body_right_hand", "body_left_hand", "body_right_wrist", "body_left_wrist",
    "body_shield", "body_right_forearm", "body_left_forearm",
    "body_right_upperarm", "body_left_upperarm", "body_right_foot",
    "body_left_foot", "body_right_ankle", "body_left_ankle", "body_right_knee",
    "body_left_knee", "body_right_leg", "body_left_leg", "body_right_pauldron",
    "body_left_pauldron", "body_weapon", "body_tail",
)
LAYERS = (
    "update_parts_total",
    "arrow_ammunition_reset",
    *SLOT_LAYERS,
    "head_hair",
    "carried_light",
    "visible_equipment",
    "body_parts_lookup",
    "body_part_assembly",
    *BODY_LAYERS,
    "arrow_restore",
)


class Wp1079SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "32be6427fad3d666938978f8337daaf454e904f7728ea98ad09992ac1d89f84c",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1079_OFFICE_UPDATE_PARTS_HEAP", self.overlay)

    def test_trace_is_scoped_to_office_and_three_actors(self) -> None:
        self.assertIn('!= "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)

    def test_trace_brackets_all_ordered_layers(self) -> None:
        self.assertEqual(len(LAYERS), 47)
        for layer in LAYERS:
            self.assertIn(layer, self.overlay)
            self.assertIn(f"'{layer}'", self.runner)
            self.assertIn(f'"{layer}"', self.stager)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "a3da0ba0bae1680fdd04a4e52665acbd4ccfe1959a6b7c20863e7aada71abebd",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1079_OFFICE_UPDATE_PARTS_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_order_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_409_153', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_update_parts_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "a7c3463fa9a20425e8e93d31da4a76c10c04477a2869f175eeefc5fe0ee90502",
        )
        self.assertIn(
            "29d412a1a72a8954eea412f6e6f2a70138e425ce924b22e43934d4b775358501",
            self.runner,
        )
        self.assertIn("$paired.Count -eq 141", self.runner)
        self.assertIn("wp1079_slot_cuirass_used_delta_total", self.runner)
        self.assertIn("wp1079_body_right_hand_used_delta_total", self.runner)

    def test_layered_route_accepts_only_exact_wp1079_image(self) -> None:
        expected = "29d412a1a72a8954eea412f6e6f2a70138e425ce924b22e43934d4b775358501"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1079Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_runtime_and_claim_boundaries(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
            self.assertEqual(entry["paired_layers"], 141)
        self.assertTrue(report["decision"]["equipment_slot_attachments_are_dominant_owner"])
        self.assertTrue(report["decision"]["preserve_actor_appearance_and_equipment"])
        self.assertTrue(report["accepted_measurements"][1]["terminal_bad_alloc_observed"])
        self.assertFalse(report["decision"]["runtime_memory_failure_repaired"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
