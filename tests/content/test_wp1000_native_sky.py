from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1000NativeSkyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (ROOT / "reports/runtime/wp1000-sky-native-rpcs3-0002/sky-native-verification.json").read_text(
                encoding="utf-8"
            )
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1000-exact-native-sky.json").read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (ROOT / "artifacts/diagnostics/wp1000-owned-goty-sky-native-rpcs3-v2/result.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1000-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.shader_pack = json.loads(
            (ROOT / "reports/shaders/wp120-shader-pack.json").read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes_all_gates(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertEqual(
            self.verification["classification"],
            "live_pass0_atmosphere_and_pass2_clouds_reach_native_rsx_backend",
        )

    def test_live_sky_contract_is_exact_and_submitted(self) -> None:
        sky = self.verification["live_sky"]
        self.assertEqual(sky["program_id"], 8)
        self.assertEqual(
            sky["program_sha256"],
            "3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a",
        )
        self.assertEqual(sky["atmosphere_pass"], 0)
        self.assertEqual(sky["cloud_pass"], 2)
        self.assertEqual(sky["native_submissions"], 2)

    def test_shader_pack_keeps_unlisted_sky_passes_fail_closed(self) -> None:
        program = next(
            item for item in self.shader_pack["programs"] if item["name"] == "sky"
        )
        self.assertEqual(program["translation"], "exact_captured_active_path_rewrite")
        self.assertEqual(program["openmw_permutations"], [self.verification["live_sky"]["program_sha256"]])
        self.assertIn("PASS_ATMOSPHERE", program["limitations"][0])
        self.assertIn("night atmosphere", program["limitations"][1])

    def test_release_and_hardware_boundaries(self) -> None:
        self.assertTrue(self.stage["rendering_behavior_changed"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["correct_sky_rendering_claimed"])
        self.assertFalse(self.report["hardware_boundary"]["wp1000_hardware_package_created"])

    def test_audit_selects_visual_ab_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1001")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1001")


if __name__ == "__main__":
    unittest.main()
