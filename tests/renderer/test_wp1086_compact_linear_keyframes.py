import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1086-ps3-compact-linear-keyframes.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1086.sh"
RUNNER = ROOT / "scripts/run-owned-goty-compact-linear-keyframes-rpcs3-wp1086.ps1"
BASE_RUNNER = ROOT / "scripts/run-owned-goty-keyframe-cache-miss-rpcs3-wp1085.ps1"
STAGER = ROOT / "tools/stage_owned_goty_compact_linear_keyframes_wp1086.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/wp1086-owned-goty-compact-linear-keyframes-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1086-compact-linear-keyframes.json"
ACCEPTED_RESULTS = tuple(
    ROOT / f"reports/runtime/wp1086-compact-linear-keyframes-rpcs3-{index:04d}/result.json"
    for index in (2, 3)
)


class Wp1086SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.base_runner = BASE_RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_overlay_is_exact_and_ps3_scoped(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "545c8dd489aea8ae9176b2175c607a3e6a1b62e4d2a5cbe53a393988a4083ada",
        )
        self.assertIn("#if !defined(__PSL1GHT__)", self.overlay)
        self.assertIn("mTangents", self.overlay)
        self.assertIn("getOutTangent", self.overlay)

    def test_compile_time_layout_contract_is_explicit(self) -> None:
        for expected in (
            "sizeof(std::pair<float, KeyT<float>>) == 8",
            "sizeof(std::pair<float, KeyT<osg::Vec3f>>) == 16",
            "sizeof(std::pair<float, KeyT<osg::Vec4f>>) == 20",
            "sizeof(std::pair<float, KeyT<osg::Quat>>) == 20",
        ):
            self.assertIn(expected, self.overlay)

    def test_nonlinear_tangents_and_interpolation_are_preserved(self) -> None:
        self.assertIn("InterpolationType_Quadratic", self.overlay)
        self.assertIn("InterpolationType_TCB", self.overlay)
        self.assertIn("mTangents.emplace_back", self.overlay)
        self.assertIn("mKeys->getOutTangent(lowIndex)", self.overlay)
        self.assertIn("mKeys->getInTangent(highIndex)", self.overlay)

    def test_packager_and_stage_bind_exact_image(self) -> None:
        self.assertIn(
            "6b2262a0fa11d80df4fd4e6ba41a57a8199349960aa887e19475ab4db9861d33",
            self.packager,
        )
        self.assertIn(
            "ee87646bf2b798c469bf99364c03cd255df9cca48f555b769342dfa4aaf34266",
            self.stager,
        )
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "8f9c5052e52d45ef3958e393a8a7ea5bb4f35afd59c320e55a5146f43fcdffec",
        )

    def test_stage_preserves_content_actors_and_capacity(self) -> None:
        staged = json.loads(STAGE_RESULT.read_text(encoding="utf-8"))
        self.assertTrue(staged["compact_ps3_linear_keyframes_enabled"])
        self.assertTrue(staged["quadratic_tcb_interpolation_preserved"])
        self.assertEqual(staged["geometry_cache_capacity"], 4096)
        self.assertEqual(staged["texture_cache_capacity"], 2048)
        self.assertFalse(staged["actor_appearance_or_equipment_suppressed"])
        self.assertFalse(staged["world_content_suppressed_for_optimization"])

    def test_layered_routes_accept_exact_wp1086_image(self) -> None:
        expected = "ee87646bf2b798c469bf99364c03cd255df9cca48f555b769342dfa4aaf34266"
        for name in (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        ):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1086Stage", text, name)
            self.assertIn(expected, text, name)
        self.assertIn("$wp1086Stage", self.base_runner)

    def test_two_warm_measurements_are_hash_bound_and_repeatable(self) -> None:
        for entry, result in zip(self.report["accepted_measurements"], ACCEPTED_RESULTS):
            observed = json.loads(result.read_text(encoding="utf-8-sig"))
            self.assertEqual(entry["result_sha256"], hashlib.sha256(result.read_bytes()).hexdigest())
            self.assertTrue(observed["wp1086_measurement_gate_passed"])
            self.assertEqual(entry["total_saved_bytes"], observed["wp1086_total_get_saved_bytes"])
            self.assertGreater(entry["total_saved_bytes"], 767000)
            self.assertGreater(entry["total_reduction_percent"], 21.5)
            self.assertEqual(entry["office_reached_count"], 0)
            self.assertFalse(entry["single_player_product_gate_passed"])

    def test_claim_boundaries_remain_open(self) -> None:
        decision = self.report["decision"]
        self.assertTrue(decision["lossless_linear_key_compaction_retained"])
        self.assertFalse(decision["office_or_class_route_advanced"])
        self.assertFalse(decision["ordinary_single_player_proven"])
        self.assertFalse(self.report["hardware"]["this_work_package_has_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
