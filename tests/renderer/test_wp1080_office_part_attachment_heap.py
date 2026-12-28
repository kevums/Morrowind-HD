import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1080-ps3-office-part-attachment-heap.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1080.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-part-attachment-heap-rpcs3-wp1080.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_part_attachment_heap_wp1080.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1080-owned-goty-office-part-attachment-heap-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1080-office-part-attachment-heap.json"
EXCLUDED_RESULT = ROOT / (
    "reports/runtime/wp1080-owned-goty-office-part-attachment-heap-rpcs3-0001/result.json"
)
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1080-owned-goty-office-part-attachment-heap-rpcs3-{index:04d}/result.json"
    for index in (2, 3)
)

LAYERS = (
    "individual_part_total",
    "part_state_setup",
    "insert_bounded_part_total",
    "actor_attach_total",
    "template_lookup",
    "attachment_node_lookup",
    "sceneutil_attach_total",
    "rig_handle",
    "rig_scan",
    "rig_clone",
    "rig_template_ref",
    "rig_finalize",
    "node_clone",
    "bone_offset_scan",
    "transform_setup",
    "node_finalize",
    "enchanted_glow",
    "part_holder",
    "sound_setup",
    "controller_setup",
)


class Wp1080SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "5b9d7a08fc7da84263702b2d8365e0f3bbe4a03f291bce8370e89ef09627f960",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("OPENMW_PS3_WP1080_OFFICE_PART_ATTACHMENT_HEAP", self.overlay)

    def test_trace_is_scoped_and_has_all_layers(self) -> None:
        self.assertIn('!= "Seyda Neen, Census and Excise Office"', self.overlay)
        for ref_id in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(ref_id, self.overlay)
        self.assertEqual(len(LAYERS), 20)
        for layer in LAYERS:
            self.assertIn(layer, self.overlay)
            self.assertIn(f"'{layer}'", self.runner)
            self.assertIn(f'"{layer}"', self.stager)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "5a8489bfb4a87dc4e50bd36af03a7009bc6dba4250f072b559f622ca811b0ae2",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1080_OFFICE_PART_ATTACHMENT_HEAP", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_source_contract_and_capacities(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_414_281', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"office_part_attachment_order_changed": False', self.stager)
        self.assertIn('"office_actors_suppressed": False', self.stager)

    def test_stage_and_runner_have_exact_identity_and_strict_pairing(self) -> None:
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "3ead032e14badfda1b016a0b9591ccb6b753d13b6fe66442b8d94bcd1ea12122",
        )
        self.assertIn(
            "f0ad39dc0ec089c30bc8c779c2870d43bfd70804747911c5c5aebee3d51cd66c",
            self.runner,
        )
        self.assertIn("$unpairedBegins.Count -eq 0", self.runner)
        self.assertIn("$individualPartPairs.Count -eq $sequenceCount", self.runner)
        self.assertIn("$sceneAttachPairs.Count -eq $sequenceCount", self.runner)
        self.assertIn("$clonePairs.Count -eq $sequenceCount", self.runner)
        self.assertIn("$records | ForEach-Object { $_.substage }", self.runner)

    def test_layered_routes_accept_only_exact_wp1080_image(self) -> None:
        expected = "f0ad39dc0ec089c30bc8c779c2870d43bfd70804747911c5c5aebee3d51cd66c"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1080Stage", text, name)
            self.assertIn(expected, text, name)

    def test_report_binds_excluded_and_accepted_runtime_evidence(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        excluded = report["excluded_runs"][0]
        self.assertEqual(
            excluded["result_sha256"], hashlib.sha256(EXCLUDED_RESULT.read_bytes()).hexdigest()
        )
        self.assertFalse(excluded["accepted_as_measurement"])
        for entry, result in zip(report["accepted_measurements"], ACCEPTED_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(entry["measurement_gate_passed"])
            self.assertEqual(entry["attachment_sequences"], observed["wp1080_sequence_count"])
            self.assertEqual(entry["trace_records"], observed["wp1080_trace_count"])
            self.assertEqual(entry["paired_layers"], observed["wp1080_paired_substage_count"])
            self.assertEqual(entry["unpaired_begins"], 0)
            self.assertEqual(entry["observed_layers"], 20)
            self.assertTrue(entry["terminal_bad_alloc_after_all_measurements"])
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_decision_targets_template_cache_without_hardware_claim(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["decision"]["template_lookup_is_dominant_owner"])
        self.assertTrue(report["decision"]["investigate_template_cache_lifetime_next"])
        self.assertTrue(report["decision"]["live_clone_template_refs_must_remain_safe"])
        self.assertTrue(report["decision"]["preserve_actor_appearance_and_equipment"])
        self.assertFalse(report["decision"]["runtime_memory_failure_repaired"])
        self.assertFalse(report["decision"]["retain_active_telemetry"])
        self.assertFalse(report["hardware"]["this_work_package_has_physical_ps3_evidence"])
        for entry in report["accepted_measurements"]:
            self.assertGreater(entry["template_lookup_fraction"], 0.86)
            self.assertLess(entry["rig_clone_fraction"] + entry["node_clone_fraction"], 0.132)


if __name__ == "__main__":
    unittest.main()
