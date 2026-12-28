import hashlib
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1073-ps3-chargen-script-precompile.patch"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1073.sh"
RUNNER = ROOT / "scripts/run-owned-goty-chargen-script-precompile-rpcs3-wp1073.ps1"
STAGER = ROOT / "tools/stage_owned_goty_chargen_script_precompile_wp1073.py"
STAGE_RESULT = ROOT / (
    "artifacts/diagnostics/"
    "wp1073-owned-goty-chargen-script-precompile-rpcs3-v1/result.json"
)
REPORT = ROOT / "reports/renderer/wp1073-chargen-script-precompile.json"


class Wp1073SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")

    def test_overlay_is_exact_and_ps3_only(self) -> None:
        self.assertEqual(
            hashlib.sha256(OVERLAY.read_bytes()).hexdigest(),
            "5d0eafabcd8d0d701854ab723e5c9f3c83c6ed98f24bbe6c21a0f61556eafb01",
        )
        self.assertIn("#if defined(__PSL1GHT__)", self.overlay)
        self.assertIn("mPs3ChargenScriptsPrecompiled", self.overlay)

    def test_initial_normal_ship_entry_is_the_only_trigger(self) -> None:
        self.assertIn("mCurrentCell == nullptr", self.overlay)
        self.assertIn('ciEqual(cellName, "Imperial Prison Ship")', self.overlay)
        self.assertIn("mPs3ChargenScriptsPrecompiled = true", self.overlay)

    def test_only_chargen_scripts_use_the_normal_compiler(self) -> None:
        self.assertIn('getRefIdString(), "chargen"', self.overlay)
        self.assertIn("scriptManager->compile(script.mId)", self.overlay)
        self.assertNotIn("mScriptText.clear", self.overlay)
        self.assertNotIn("mScripts.emplace", self.overlay)

    def test_trace_measures_compilation_and_memory(self) -> None:
        self.assertIn("OPENMW_PS3_CHARGEN_PRECOMPILE", self.overlay)
        self.assertIn("matched=%llu succeeded=%llu failed=%llu", self.overlay)
        self.assertIn("before_used=%d after_used=%d retained_used=%d", self.overlay)
        self.assertIn("before_available=%u after_result=%d", self.overlay)

    def test_packager_requires_exact_raw_image_and_marker(self) -> None:
        self.assertIn(
            "5126fd3215b7555e213747d040971412151f53bfc1c71a8dc25d138e81913fcd",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_CHARGEN_PRECOMPILE", self.packager)
        self.assertIn("MWScript::ScriptManager::compile", self.packager)
        self.assertIn("contains TES3MP session symbols", self.packager)

    def test_stager_preserves_content_and_cache_capacity(self) -> None:
        self.assertIn('"source_work_package": "WP-1068"', self.stager)
        self.assertIn('"optimized_loaded_image_bytes": 57_406_272', self.stager)
        self.assertIn('"loaded_image_growth_vs_wp1068_bytes": 1_480', self.stager)
        self.assertIn('"geometry_cache_capacity": 4096', self.stager)
        self.assertIn('"texture_cache_capacity": 2048', self.stager)
        self.assertIn('"chargen_script_content_suppressed": False', self.stager)
        self.assertIn('"physical_hardware_target": False', self.stager)

    def test_stage_result_has_exact_identity(self) -> None:
        spec = importlib.util.spec_from_file_location("stage_wp1073", STAGER)
        self.assertIsNotNone(spec)
        self.assertEqual(
            hashlib.sha256(STAGE_RESULT.read_bytes()).hexdigest(),
            "be346785f8e6dc1e135b27dd119e4472fe1f6981931f94384ad89ad542bafa6f",
        )
        self.assertIn(
            "0ba728fa8e2b65d882d5c063c06f3bc24525ab2f8f4c1154d30a56489a6bb3de",
            self.runner,
        )

    def test_layered_route_accepts_only_the_exact_wp1073_image(self) -> None:
        expected = "0ba728fa8e2b65d882d5c063c06f3bc24525ab2f8f4c1154d30a56489a6bb3de"
        names = (
            "run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for name in names:
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertIn("$wp1073Stage", text, name)
            self.assertIn(expected, text, name)


class Wp1073RuntimeDecision(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_result_is_rejected_without_completion_claim(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-1073")
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(
            self.report["decision"][
                "retain_chargen_precompile_as_active_optimization"
            ]
        )

    def test_exact_accepted_evidence_hashes_are_preserved(self) -> None:
        for key in (
            "accepted_cold_negative_runtime",
            "accepted_warm_negative_runtime",
        ):
            runtime = self.report[key]
            evidence = ROOT / runtime["evidence"]
            self.assertEqual(
                hashlib.sha256((evidence / "result.json").read_bytes()).hexdigest(),
                runtime["result_sha256"],
            )
            self.assertEqual(
                hashlib.sha256((evidence / "TTY.log").read_bytes()).hexdigest(),
                runtime["tty_sha256"],
            )

    def test_all_target_scripts_compile_but_warm_office_regresses(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["scripts_matched"], 21)
        self.assertEqual(warm["scripts_succeeded"], 21)
        self.assertEqual(warm["scripts_failed"], 0)
        self.assertEqual(warm["chargen_compile_failure_lines"], 0)
        self.assertEqual(warm["office_available_delta_vs_wp1068_bytes"], -131_072)
        self.assertFalse(self.report["decision"]["office_headroom_improved"])

    def test_performance_does_not_close_runtime_or_office_gate(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertTrue(warm["performance_gate_passed"])
        self.assertEqual(warm["std_bad_alloc_count"], 20)
        self.assertEqual(warm["cell_enomem_lines"], 4)
        self.assertEqual(warm["first_office_mesh_failure"], "furn_log_04")
        self.assertFalse(warm["runtime_safety_gate_passed"])
        self.assertFalse(warm["office_reached"])
        self.assertFalse(warm["class_choice_reached"])

    def test_excluded_attempts_cannot_support_the_decision(self) -> None:
        excluded = self.report["excluded_runtime_attempts"]
        self.assertEqual(len(excluded), 2)
        self.assertTrue(all(not item["accepted_for_decision"] for item in excluded))

    def test_product_and_hardware_gates_remain_open(self) -> None:
        warm = self.report["accepted_warm_negative_runtime"]
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertFalse(warm["single_player_product_gate_passed"])
        self.assertFalse(self.report["hardware"]["package_created"])
        self.assertFalse(self.report["hardware"]["test_requested"])
        self.assertFalse(self.report["hardware"]["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
