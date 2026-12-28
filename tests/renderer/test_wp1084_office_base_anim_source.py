import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1084-ps3-office-base-anim-source.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1084.sh"
RUNNER = ROOT / "scripts/run-owned-goty-office-base-anim-source-rpcs3-wp1084.ps1"
STAGER = ROOT / "tools/stage_owned_goty_office_base_anim_source_wp1084.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1084-owned-goty-office-base-anim-source-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1084-office-base-anim-source.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1084-owned-goty-office-base-anim-source-rpcs3-{index:04d}/result.json"
    for index in (2, 3)
)


class Wp1084SourceContract(unittest.TestCase):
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
            "ecfca425d882a9d81bbed8bad00410fd1ffc78932ab4d532ef915e0a0b110e80",
        )
        self.assertIn("OPENMW_PS3_WP1084_BASE_ANIM_SOURCE_SUBSTAGE", self.overlay)
        self.assertIn("OPENMW_PS3_WP1084_BASE_ANIM_SOURCE_ACTOR", self.overlay)
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)

    def test_only_three_required_office_actors_are_bracketed(self) -> None:
        for actor in ("chargen door guard", "chargen captain", "chargen class"):
            self.assertIn(actor, self.overlay)
        self.assertIn('getNameId() != "Seyda Neen, Census and Excise Office"', self.overlay)

    def test_wp1082_cache_reclaim_is_retained(self) -> None:
        self.assertIn("getSceneManager()->clearCache()", self.overlay)
        self.assertIn("live_clone_template_refs_preserved=1", self.overlay)
        self.assertNotIn("getResourceSystem()->clearCache()", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "7ef290a4fcb575bd7977527255192383aacf935a85c54b107947ca9759f2ace8",
            self.packager,
        )
        self.assertIn(
            "0a15d4bb8687f6db916c2e10d712098f347458fd35b7283e644821d2ffd76b9c",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "1993d2932345c4524062ad06f95ffc89f3d1368fedee85c1e73eb8fbee9ebd10",
        )

    def test_stage_preserves_content_capacity_and_compact_key_baseline(self) -> None:
        staged = json.loads(STAGE_RESULT.read_text(encoding="utf-8"))
        self.assertEqual(staged["geometry_cache_capacity"], 4096)
        self.assertEqual(staged["texture_cache_capacity"], 2048)
        self.assertFalse(staged["actor_appearance_or_equipment_suppressed"])
        self.assertFalse(staged["world_content_suppressed_for_optimization"])
        self.assertTrue(staged["single_player_first_image"])

    def test_layered_routes_accept_exact_wp1084_image(self) -> None:
        expected = "0a15d4bb8687f6db916c2e10d712098f347458fd35b7283e644821d2ffd76b9c"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1084Stage", text, name)
            self.assertIn(expected, text, name)

    def test_two_warm_measurements_are_hash_bound_and_complete(self) -> None:
        for entry, result in zip(self.report["accepted_measurements"], ACCEPTED_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(observed["wp1084_measurement_gate_passed"])
            self.assertEqual(entry["actor_event_count"], 6)
            self.assertEqual(entry["trace_records"], 72)
            self.assertEqual(entry["total_used_delta_bytes"], observed["wp1084_total_used_delta_bytes"])
            self.assertEqual(entry["keyframe_get_used_delta_bytes"], observed["wp1084_keyframe_get_used_delta_bytes"])
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_keyframe_load_is_repeatably_dominant(self) -> None:
        for entry in self.report["accepted_measurements"]:
            self.assertGreater(entry["keyframe_get_fraction"], 0.977)
            self.assertLess(entry["captain_total_used_delta_bytes"], 27000)
            self.assertLess(entry["class_total_used_delta_bytes"], 27000)
            self.assertEqual(entry["cache_system_released_bytes"], 0)

    def test_decision_pivots_to_first_keyframe_cache_miss(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["shared_keyframe_load_is_dominant_owner"])
        self.assertFalse(decision["per_actor_controller_maps_are_primary_target"])
        self.assertTrue(decision["retain_compact_quaternion_keys"])
        self.assertTrue(decision["decompose_first_keyframe_cache_miss_next"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
