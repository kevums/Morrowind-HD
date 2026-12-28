from __future__ import annotations

import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class Wp1064MinSizeRelContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stage = (ROOT / "tools/stage_owned_goty_minsizerel_wp1064.py").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-minsizerel-rpcs3-wp1064.ps1"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1064.sh"
        ).read_text(encoding="utf-8")
        cls.compiler_patch = (
            ROOT / "overlays/gcc-13.2.0/wp1064-ps3-os-inline-savres.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1064-minsizerel-single-player-memory.json"
            ).read_text(encoding="utf-8")
        )

    def test_compiler_patch_forces_all_savres_inline_for_ps3_hybrid_abi(self) -> None:
        self.assertIn("if (TARGET_ELF && TARGET_AIX)", self.compiler_patch)
        self.assertIn("SAVE_INLINE_FPRS | REST_INLINE_FPRS", self.compiler_patch)
        self.assertIn("SAVE_INLINE_GPRS | REST_INLINE_GPRS", self.compiler_patch)
        self.assertIn("SAVE_INLINE_VRS | REST_INLINE_VRS", self.compiler_patch)
        self.assertIn("discard the caller's return", self.compiler_patch)

    def test_packager_rejects_non_inline_savres(self) -> None:
        self.assertIn("verify_ps3_inline_savres.py", self.packager)
        self.assertIn("--objdump", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)

    def test_stage_records_exact_safe_image_and_no_stack_bias(self) -> None:
        self.assertIn('"optimized_loaded_image_bytes": 53539032', self.stage)
        self.assertIn('"loaded_image_bytes_recovered": 4223912', self.stage)
        self.assertIn('"inline_savres_branch_count": 0', self.stage)
        self.assertIn('"main_stack_bias_enabled": False', self.stage)
        self.assertIn('"world_content_suppressed_for_optimization": False', self.stage)

    def test_runner_keeps_blank_exterior_and_product_gates_explicit(self) -> None:
        self.assertIn("$maximumActivated -gt 0", self.runner)
        self.assertIn("$maximumResidents -gt 20", self.runner)
        self.assertIn("$minimumDormant -lt 296", self.runner)
        self.assertIn(
            "wp1064_exterior_world_blank_beyond_retained_corridor = (-not $exteriorGate)",
            self.runner,
        )
        self.assertIn("wp1064_physical_ps3_claimed = $false", self.runner)

    def test_report_rejects_whole_engine_minsizerel_for_shipping(self) -> None:
        self.assertFalse(self.report["passed"])
        self.assertTrue(self.report["compiler_abi"]["abi_gate_passed"])
        self.assertFalse(
            self.report["decision"]["adopt_whole_engine_minsizerel_as_shipping_profile"]
        )
        warm = self.report["accepted_warm_runtime"]
        self.assertFalse(warm["memory_gate_passed"])
        self.assertFalse(warm["performance_gate_passed"])
        self.assertEqual(warm["exterior_activated"], 0)
        self.assertEqual(warm["exterior_dormant_references"], 296)
        self.assertFalse(self.report["hardware"]["test_requested"])


if __name__ == "__main__":
    unittest.main()
