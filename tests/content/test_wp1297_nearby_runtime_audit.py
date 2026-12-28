import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("wp1297", Path(__file__).resolve().parents[2] / "tools/analyze_nearby_baseline_wp1297.py")
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class NearbyRuntimeAudit(unittest.TestCase):
    def test_emulator_freeze_not_hidden_by_healthy_memory(self):
        result = AUDIT.inspect_logs("available=33554432\n", "Access violation reading location 0x10\nEmulation has been frozen")
        self.assertTrue(result["checks"]["memory_floor_12mib"])
        self.assertFalse(result["checks"]["no_runtime_faults"])

    def test_missing_emulator_log_is_not_success(self):
        self.assertFalse(AUDIT.inspect_logs("", "")["checks"]["emulator_log_present"])

    def test_paging_activity_rejects_nearby_claim(self):
        result = AUDIT.inspect_logs("OPENMW_PS3_WP1196_OBJECT_CHUNK schema=1 accepted_instances=16", "log")
        self.assertFalse(result["checks"]["no_object_paging_activity"])

    def test_interior_or_single_exterior_sample_is_not_continuity(self):
        marker = "OPENMW_PS3_WP1055_RACE_TRAVERSAL_STATE schema=1 stage=0 elapsed=10.5 updates=2 cell_type=exterior cell= grid_x=16 grid_y=4 x=0\n"
        self.assertFalse(AUDIT.inspect_logs(marker, "log")["checks"]["exterior_updates_continue"])
        two = marker + marker.replace("elapsed=10.5", "elapsed=16.5")
        self.assertTrue(AUDIT.inspect_logs(two, "log")["checks"]["exterior_updates_continue"])
        self.assertFalse(AUDIT.inspect_logs(two.replace("cell_type=exterior", "cell_type=interior"), "log")["checks"]["exterior_updates_continue"])

    def test_low_or_missing_memory_fails(self):
        for tty in ("", "available=33554432\navailable=8388608\n"):
            self.assertFalse(AUDIT.inspect_logs(tty, "log")["checks"]["memory_floor_12mib"])


if __name__ == "__main__":
    unittest.main()
