import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp860-camera-path-cache-certification.json"


class CameraPathCacheEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_full_goty_gate_passed_three_times(self) -> None:
        self.assertEqual(self.report["work_package"], "WP-860")
        runs = self.report["rpcs3"]["runs"]
        self.assertEqual(len(runs), 3)
        self.assertTrue(all(run["gate_passed"] for run in runs))
        self.assertTrue(all(run["fatal_lines"] == 0 for run in runs))
        self.assertTrue(all(run["allocation_markers"] == 0 for run in runs))
        self.assertEqual(self.report["rpcs3"]["post_session_grace_seconds"], 180)

    def test_frame_is_identical_across_runs(self) -> None:
        frame = self.report["rpcs3"]["repeatable_frame"]
        self.assertTrue(frame["identical_across_runs"])
        self.assertEqual(frame["fnv1a64"], "9b9677352c51502d")
        self.assertEqual(
            frame["sha256"],
            "30d0d2730cfb25d21c2644c74a7376157da25a98d563cd618a813f636e001c8e",
        )

    def test_camera_path_fix_preserves_first_parent_semantics(self) -> None:
        root_cause = self.report["bad_allocation_diagnosis"]["root_cause"]
        self.assertIn("parent index zero", root_cause["semantic_contract"])
        self.assertIn("root-to-leaf", root_cause["semantic_contract"])
        self.assertEqual(
            root_cause["overlay"]["sha256"],
            "5718d242df3442a673c93a3632e858504d61b1d475a0168ca707811b12b6a64b",
        )

    def test_package_remains_free_and_rpcs3_only(self) -> None:
        package = self.report["build"]["package"]
        self.assertFalse(package["contains_bethesda_content"])
        self.assertTrue(package["rpcs3_only"])
        self.assertFalse(package["hardware_test_target"])
        self.assertFalse(self.report["scope"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
