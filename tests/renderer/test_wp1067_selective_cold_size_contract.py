import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1067SelectiveColdSizeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = (
            ROOT
            / "overlays/openmw-0.51.0/wp1067-ps3-selective-cold-size.patch"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1067.sh"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_owned_goty_selective_cold_size_wp1067.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-selective-cold-size-rpcs3-wp1067.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1067-selective-cold-size.json").read_text(
                encoding="utf-8"
            )
        )
        cls.warm = json.loads(
            (
                ROOT
                / "reports/runtime/wp1067-owned-goty-selective-cold-size-rpcs3-0002/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0243-retain-selective-cold-size-without-claiming-memory-completion.md"
        ).read_text(encoding="utf-8")

    def test_overlay_is_narrow_and_null_safe(self) -> None:
        for token in (
            "OPENMW_PS3_SELECTIVE_COLD_SIZE",
            'mwlua/(.*bindings|stats|types/.*)\\\\.cpp$',
            '/lua/(utilpackage|asyncpackage|storage)\\\\.cpp$',
            "COMPILE_OPTIONS -Os",
            'record.empty() ? "" : record.data()',
        ):
            self.assertIn(token, self.overlay)
        for hot_path in (
            "mwrender",
            "mwworld",
            "luamanagerimp",
            "resource/scenemanager",
            "mwphysics",
            "mwinput",
        ):
            self.assertNotIn(f'MATCHES "{hot_path}', self.overlay)

    def test_exact_same_source_static_ab_is_recorded(self) -> None:
        static = self.report["same_source_static_ab"]
        self.assertEqual(static["selective_off_loaded_bytes"], 65_876_952)
        self.assertEqual(static["selective_on_loaded_bytes"], 60_110_920)
        self.assertEqual(static["loaded_bytes_recovered"], 5_766_032)
        self.assertEqual(static["reduction_percent"], 8.752)
        self.assertTrue(static["static_margin_was_a_hypothesis_not_runtime_proof"])

    def test_hot_release_scope_and_abi_gates_are_recorded(self) -> None:
        profile = self.report["build_profile"]
        image = self.report["cell_image"]
        self.assertEqual(profile["cmake_build_type"], "Release")
        self.assertFalse(profile["whole_engine_minsizerel"])
        self.assertEqual(profile["selective_translation_units"], 57)
        self.assertEqual(len(profile["representative_hot_translation_units_release_o3_without_os"]), 6)
        self.assertEqual(image["linked_imports"], 585)
        self.assertEqual(image["inline_savres_helper_branches"], 0)

    def test_packager_enforces_single_player_and_cell_pipeline(self) -> None:
        for token in (
            "OpenMWPS3::Tes3mp",
            "verify_ps3_inline_savres.py",
            "ppu-strip",
            "sprxlinker",
            "verify_ps3_linked_elf_import_table.py",
            "make_self_npdrm",
        ):
            self.assertIn(token, self.packager)

    def test_stage_is_eboot_only_and_never_hardware(self) -> None:
        for token in (
            '"only_payload_changes_from_wp1064": [EBOOT_PATH.as_posix()]',
            '"physical_hardware_target": False',
            '"physical_ps3_evidence": False',
            '"world_content_suppressed_for_optimization": False',
            '"same_source_off_loaded_image_bytes": 65876952',
            '"optimized_loaded_image_bytes": 60110920',
        ):
            self.assertIn(token, self.stager)

    def test_runner_requires_exact_profile_and_keeps_product_gate_separate(self) -> None:
        for token in (
            "d193ee4d0438c81cfe311f51878d4e4148c78a05c45256cb0a2f22bad88f000d",
            "$staticMemoryGate",
            "$performanceGate",
            "$exteriorGate",
            "$officeGate",
            "$singlePlayerProductGate",
            "wp1067_physical_ps3_claimed = $false",
        ):
            self.assertIn(token, self.runner)

    def test_layered_route_runners_accept_only_the_exact_wp1067_image(self) -> None:
        eboot_hash = (
            "d193ee4d0438c81cfe311f51878d4e4148c78a05c45256cb0a2f22bad88f000d"
        )
        paths = (
            "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1",
            "scripts/run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            "scripts/run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1",
            "scripts/run-owned-goty-canonical-class-choice-rpcs3-wp1061.ps1",
            "scripts/run-owned-goty-interior-transition-reclaim-rpcs3-wp1062.ps1",
        )
        for relative in paths:
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("WP-1067", text)
            self.assertIn(eboot_hash, text)

    def test_warm_runtime_proves_performance_and_rejects_memory(self) -> None:
        self.assertFalse(self.warm["llvm_compilation_observed"])
        self.assertTrue(self.warm["native_world_active_observed"])
        self.assertTrue(self.warm["wp1067_route_preserved"])
        self.assertTrue(self.warm["wp1067_performance_gate_passed"])
        self.assertGreater(self.warm["wp1067_sim_fps_average"], 44.0)
        self.assertEqual(self.warm["wp1067_office_available"], 368_640)
        self.assertEqual(self.warm["wp1055_std_bad_alloc_count"], 16)
        self.assertEqual(self.warm["cell_enomem_lines"], 3)
        self.assertEqual(self.warm["wp1067_maximum_activated"], 0)
        self.assertEqual(self.warm["wp1067_maximum_residents"], 20)
        self.assertEqual(self.warm["wp1067_minimum_dormant"], 296)
        self.assertFalse(self.warm["wp1067_office_gate_passed"])
        self.assertFalse(self.warm["wp1067_single_player_product_gate_passed"])

    def test_report_rejects_completion_and_hardware_claims(self) -> None:
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["decision"]["adopt_as_complete_shipping_profile"])
        self.assertTrue(self.report["decision"]["retain_selective_cold_size_overlay"])
        self.assertFalse(self.report["hardware"]["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware"]["package_created"])
        self.assertFalse(self.report["hardware"]["test_requested"])

    def test_adr_preserves_evidence_boundary_and_next_real_gate(self) -> None:
        for token in (
            "not a physical-PS3 frame-rate claim",
            "Do not create a hardware package",
            "another 2.50 MiB",
            "progressive policy",
            "RPCS3 evidence does not prove physical single-player",
        ):
            self.assertIn(token, self.adr)


if __name__ == "__main__":
    unittest.main()
