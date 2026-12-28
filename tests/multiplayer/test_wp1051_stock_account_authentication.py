import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class Wp1051StockAccountAuthenticationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(
            (ROOT / "reports/multiplayer/wp1051-stock-account-authentication-and-sustained-network.json").read_text()
        )
        cls.protocol = (ROOT / "platform/ps3/multiplayer/Tes3mpProtocol.cpp").read_text()
        cls.session = (ROOT / "platform/ps3/multiplayer/Tes3mpSession.cpp").read_text()
        cls.bridge = (ROOT / "platform/ps3/multiplayer/Tes3mpGameplayBridge.cpp").read_text()

    def test_report_keeps_partial_result_and_physical_boundary_explicit(self):
        self.assertFalse(self.report["passed"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["claims"]["sustained_endpoint_actor_pixel_gate_passed"])
        self.assertFalse(self.report["claims"]["tes3mp_product_complete"])
        self.assertFalse(self.report["claims"]["physical_ps3_evidence"])
        self.assertTrue(self.report["priority_decision"]["tes3mp_specific_work_parked"])
        self.assertEqual(self.report["priority_decision"]["active_product_gate"], "base Morrowind single-player")

    def test_stock_password_dialog_and_response_are_implemented(self):
        self.assertIn("ID_GUI_MESSAGEBOX", self.protocol)
        self.assertIn("makeAccountPasswordResponse", self.protocol)
        self.assertIn("respondToAccountGui", self.session)
        self.assertIn("OPENMW_PS3_TES3MP_ACCOUNT_GUI", self.bridge)

    def test_report_records_network_pass_and_pixel_inconclusive(self):
        run = self.report["validation"]["rpcs3_run"]
        self.assertEqual(run["anchor_updates_completed"], 6)
        self.assertEqual(run["guest_updates_applied"], 6)
        self.assertTrue(run["session_active_at_anchor_end"])
        self.assertFalse(run["final_gate_passed"])
        self.assertEqual(run["actor_pixel_epochs_verified"], 1)


if __name__ == "__main__":
    unittest.main()
