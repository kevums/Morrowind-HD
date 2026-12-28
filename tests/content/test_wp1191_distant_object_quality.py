import hashlib, json, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1191-distant-object-quality.json"

class Wp1191Contract(unittest.TestCase):
    def test_policy_and_runtime_bridge(self):
        quality = (ROOT / "platform/ps3/renderer/GraphicsQualityPolicy.hpp").read_text()
        combined = (ROOT / "platform/ps3/renderer/CombinedLoadPerformancePolicy.hpp").read_text()
        runtime = (ROOT / "platform/ps3/renderer/OpenMwPerformanceRuntime.cpp").read_text()
        self.assertIn("return { 1, 50, 50, 4, false };", quality)
        self.assertIn("return { 2, 75, 75, 2, true };", quality)
        self.assertIn("return { 3, 100, 100, 1, true };", quality)
        self.assertIn("combinedLoadDistantObjectActivationRadius", combined)
        self.assertIn("combinedLoadDistantObjectResidentTarget", combined)
        self.assertIn("setPs3DistantObjectQuality", runtime)

    def test_scene_contract_and_rpc_gate(self):
        patch = (ROOT / "overlays/openmw-0.51.0/wp1191-ps3-distant-object-quality.patch").read_text()
        runner = (ROOT / "scripts/run-distant-object-quality-rpcs3-wp1191.ps1").read_text()
        self.assertIn("OPENMW_PS3_WP1191_DISTANT_OBJECT_QUALITY", patch)
        self.assertIn("near_radius=2048", patch)
        self.assertIn("memory_floor=12582912", patch)
        self.assertIn("activation_radius=3072\\.0 retirement_radius=3584\\.0", runner)
        evidence = json.loads((ROOT / "reports/runtime/wp1191-distant-object-quality-rpcs3-0007/result.json").read_text())
        self.assertTrue(evidence["passed"])
        self.assertEqual(evidence["balanced_residency_updates"], 4)

    def test_save_safe_package(self):
        package = json.loads(REPORT.read_text())["hardware_package"]
        path = ROOT / package["path"]
        self.assertEqual(path.stat().st_size, package["bytes"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), package["sha256"])
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["bethesda_game_data_included"])

if __name__ == "__main__": unittest.main()
