from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1006CloudFrozenPixelAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1006-cloud-frozen-pixel-ab-rpcs3-0002/cloud-frozen-pixel-ab-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1006-same-submit-cloud-front-face-pixel-ab.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1006-owned-goty-cloud-frozen-pixel-ab-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp1006-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")

    def test_formal_verifier_accepts_the_negative_result(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertEqual(
            self.verification["classification"],
            "same_submit_front_face_compensation_changes_zero_full_frame_pixels",
        )

    def test_full_frame_pair_is_exact_and_unchanged(self) -> None:
        contract = self.verification["same_submit_contract"]
        pixels = self.verification["pixel_comparison"]
        self.assertTrue(contract["same_packet"])
        self.assertEqual((contract["width"], contract["height"]), (1280, 720))
        self.assertEqual(contract["control_fnv1a64"], "597f2949b08a260f")
        self.assertEqual(
            contract["control_fnv1a64"], contract["compensated_fnv1a64"]
        )
        self.assertEqual(pixels["total_pixels"], 921600)
        self.assertEqual(pixels["changed_pixels"], 0)
        self.assertEqual(pixels["maximum_channel_delta"], 0)

    def test_front_face_only_repair_is_not_adopted_or_overclaimed(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["wp1005_cpu_raster_candidate_repair_retained"])
        self.assertFalse(finding["front_face_inversion_changes_full_frame_pixels"])
        self.assertTrue(finding["front_face_only_production_repair_rejected"])
        self.assertFalse(finding["cloud_framebuffer_contribution_proved"])
        self.assertFalse(self.report["claims"]["correct_cloud_pixels"])
        self.assertFalse(self.report["claims"]["physical_ps3_rendering"])

    def test_stage_freezes_one_packet_without_wp1005_compensation(self) -> None:
        sentinels = set(self.stage["enabled_sentinels"])
        self.assertTrue(self.stage["cloud_frozen_pixel_ab_same_submit"])
        self.assertEqual(self.stage["cloud_frozen_pixel_ab_width"], 1280)
        self.assertEqual(self.stage["cloud_frozen_pixel_ab_height"], 720)
        self.assertIn("wp1006-cloud-frozen-pixel-ab.enabled", sentinels)
        self.assertNotIn("wp1005-cloud-front-face-compensation.enabled", sentinels)
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_banded_capture_is_bounded_and_release_disabled(self) -> None:
        for marker in (
            "Wp1006CloudFrozenMappedBytes",
            "Wp1006CloudFrozenRowsPerBand = 199",
            "static const bool wp1006Enabled",
            "gcmMapMainMemory",
            "gcmUnmapEaIoAddress",
            "sysMemoryFree",
            "GCM_TRANSFER_LOCAL_TO_MAIN",
        ):
            self.assertIn(marker, self.backend)
        self.assertEqual(self.report["diagnostic_boundary"]["mapped_memory_bytes"], 1048576)
        self.assertFalse(self.report["diagnostic_boundary"]["release_default"])

    def test_audit_selects_cull_disabled_same_submit_ab_without_hardware(self) -> None:
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1007")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["hardware_boundary"]["wp1006_hardware_package_created"])
        self.assertIn("openmw_ps3_wp1006_cloud_frozen_ab.txt", self.runner)
        self.assertIn("'WP-1006'", self.runner)


if __name__ == "__main__":
    unittest.main()
