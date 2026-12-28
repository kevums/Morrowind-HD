import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1085-ps3-keyframe-cache-miss.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1085.sh"
RUNNER = ROOT / "scripts/run-owned-goty-keyframe-cache-miss-rpcs3-wp1085.ps1"
STAGER = ROOT / "tools/stage_owned_goty_keyframe_cache_miss_wp1085.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1085-owned-goty-keyframe-cache-miss-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1085-keyframe-cache-miss.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1085-keyframe-cache-miss-rpcs3-{index:04d}/result.json"
    for index in (1, 2)
)


class Wp1085SourceContract(unittest.TestCase):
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
            "90293d03811ff0799734aaea2a33ac5bbf9d33f333904117037e05f3bb8e0ae2",
        )
        self.assertIn("OPENMW_PS3_WP1085_KEYFRAME_CACHE_MISS_SUBSTAGE", self.overlay)
        self.assertIn("OPENMW_PS3_WP1085_KEYFRAME_CACHE_MISS_ACTOR", self.overlay)
        self.assertIn("reader_parse_before", self.runner)
        self.assertIn("load_kf_ready", self.runner)
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)

    def test_only_three_required_office_actors_are_bracketed(self) -> None:
        for actor in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(actor, self.overlay)
        self.assertIn('getNameId() != "Seyda Neen, Census and Excise Office"', self.overlay)

    def test_wp1082_cache_reclaim_is_retained(self) -> None:
        self.assertIn("OPENMW_PS3_WP1085_OFFICE_NPC_CACHE_RECLAIM", self.overlay)
        self.assertIn("live_clone_template_refs_preserved=1", self.overlay)
        self.assertNotIn("getResourceSystem()->clearCache()", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "1b184c33caea1fdf25be89c29dd36347644bbc934b961a3d0be89ed6393687bf",
            self.packager,
        )
        self.assertIn(
            "259fcd65a7c89be5b1951af7f98b3699efff6700a0055ab196a8d6c2f1b115cc",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "e1385a90b88b75aa428e505be0b1ca231c685c354ba4cdeabe9cedd5a0a37d4f",
        )

    def test_stage_preserves_content_and_capacity(self) -> None:
        staged = json.loads(STAGE_RESULT.read_text(encoding="utf-8"))
        self.assertEqual(staged["geometry_cache_capacity"], 4096)
        self.assertEqual(staged["texture_cache_capacity"], 2048)
        self.assertFalse(staged["actor_appearance_or_equipment_suppressed"])
        self.assertFalse(staged["world_content_suppressed_for_optimization"])
        self.assertTrue(staged["single_player_first_image"])

    def test_layered_routes_accept_exact_wp1085_image(self) -> None:
        expected = "259fcd65a7c89be5b1951af7f98b3699efff6700a0055ab196a8d6c2f1b115cc"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1085Stage", text, name)
            self.assertIn(expected, text, name)

    def test_two_measurements_are_hash_bound_and_complete(self) -> None:
        for entry, result in zip(self.report["accepted_measurements"], ACCEPTED_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(observed["wp1085_measurement_gate_passed"])
            self.assertEqual(entry["actor_event_count"], 6)
            self.assertEqual(entry["trace_records"], 21)
            self.assertEqual(entry["total_get_used_delta_bytes"], observed["wp1085_total_get_used_delta_bytes"])
            self.assertEqual(entry["raw_nif_parse_used_delta_bytes"], observed["wp1085_raw_nif_parse_used_delta_bytes"])
            self.assertEqual(entry["peak_stage"], "load_kf_ready")
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_parse_phase_is_repeatably_dominant_and_retained(self) -> None:
        for entry in self.report["accepted_measurements"]:
            self.assertGreater(entry["raw_nif_parse_fraction"], 0.983)
            self.assertGreater(entry["retained_fraction"], 0.9999)
            self.assertLess(entry["raw_nif_release_used_delta_bytes"], -74000)
            self.assertEqual(entry["cache_insert_used_delta_bytes"], 128)

    def test_decision_keeps_product_and_hardware_gates_open(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["raw_nif_parse_phase_is_dominant_allocation_boundary"])
        self.assertTrue(decision["retain_compact_quaternion_keys"])
        self.assertTrue(decision["inspect_and_sever_unneeded_retained_parsed_record_ownership_next"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
