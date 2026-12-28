import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1192-shared-water-frames.json"


class Wp1192Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = (ROOT / "overlays/openmw-0.51.0/wp1192-ps3-shared-water-frames.patch").read_text()
        cls.applier = (ROOT / "scripts/apply-openmw-shared-water-frames-wp1192.sh").read_text()
        cls.builder = (ROOT / "scripts/build-openmw-shared-water-frames-wp1192.sh").read_text()
        cls.runner = (ROOT / "scripts/run-shared-water-frames-rpcs3-wp1192.ps1").read_text()
        cls.helper = (ROOT / "scripts/wp1192-vgamepad-exterior-entry.py").read_text()

    def test_ps3_reuses_texture_objects_only(self):
        self.assertIn("mPs3SimpleWaterTextures", self.patch)
        self.assertIn("auto& textures = mPs3SimpleWaterTextures", self.patch)
        self.assertIn("texture_objects=shared", self.patch)
        self.assertIn("world_local_states=separate", self.patch)
        self.assertIn("world_local_controllers=separate", self.patch)

    def test_desktop_keeps_existing_uncached_behavior(self):
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("auto& textures = uncachedTextures", self.patch)
        self.assertIn("constexpr bool loadTextures = true", self.patch)

    def test_apply_and_build_contract(self):
        self.assertIn("wp1192-ps3-shared-water-frames.patch", self.applier)
        self.assertIn("OPENMW_PS3_WP1192_SHARED_WATER_FRAMES", self.builder)
        self.assertIn("openmw-wp1192-raw.elf", self.builder)

    def test_exterior_gate_waits_for_actual_door_focus(self):
        self.assertIn("wp1192-vgamepad-exterior-entry.py", self.runner)
        self.assertIn("focus=in_de_ship_cabindoor", self.helper)
        self.assertIn("for attempt in range(1, 21)", self.helper)
        self.assertIn("XUSB_GAMEPAD_A", self.helper)
        self.assertIn("cell_type=exterior", self.runner)
        self.assertIn("exterior_route_required = $false", self.runner)
        self.assertIn("wp1191-distant-object-quality-rpcs3-0007", self.runner)

    def test_runtime_and_save_safe_package(self):
        report = json.loads(REPORT.read_text())
        evidence = json.loads(
            (ROOT / report["current_rpcs3"]["evidence"] / "result.json").read_text()
        )
        self.assertTrue(evidence["passed"])
        self.assertTrue(evidence["native_world_active_observed"])
        self.assertEqual(evidence["shared_water_frame_count"], 32)
        self.assertEqual(evidence["fatal_lines"], 0)
        package = report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(
            hashlib.sha256(package_path.read_bytes()).hexdigest(), package["sha256"]
        )
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["bethesda_game_data_included"])


if __name__ == "__main__":
    unittest.main()
