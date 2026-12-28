from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1009SkyDepthContractAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1009-source-sky-depth-contract-audit.json").read_text(encoding="utf-8")
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text(encoding="utf-8")
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(encoding="utf-8")

    def test_live_packet_preserves_standard_source_depth_contract(self) -> None:
        packet = self.report["live_packet_contract"]
        self.assertTrue(packet["cloud_depth_test"])
        self.assertFalse(packet["cloud_depth_write"])
        self.assertEqual(packet["cloud_depth_compare"], "LessOrEqual")
        self.assertEqual(packet["cloud_depth_range"], [0.0, 1.0])

    def test_ps3_clear_viewport_and_compare_match_standard_depth(self) -> None:
        contract = self.report["ps3_contract"]
        self.assertEqual(contract["observed_first_depth_pixel"], "ffffff00")
        self.assertEqual(contract["viewport_depth_scale"], 0.5)
        self.assertEqual(contract["viewport_depth_offset"], 0.5)
        self.assertIn("rsxSetClearDepthStencil(mContext, 0xffffffffU)", self.device)
        self.assertIn("GCM_LEQUAL", self.backend)
        self.assertIn("osg::Depth::LEQUAL", self.bridge)

    def test_diagnostic_depth_disable_is_not_adopted(self) -> None:
        decision = self.report["decision"]
        self.assertFalse(decision["force_depth_off_in_production"])
        self.assertFalse(decision["flip_to_gequal_without_live_reversed_packet"])
        self.assertTrue(decision["preserve_source_contract"])
        self.assertFalse(self.report["claims"]["source_correct_cloud_repair_selected"])

    def test_depth_surface_census_is_selected_without_hardware(self) -> None:
        follow_on = self.report["selected_follow_on"]
        self.assertEqual(follow_on["work_package"], "WP-1010")
        self.assertFalse(follow_on["hardware_test_required"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
