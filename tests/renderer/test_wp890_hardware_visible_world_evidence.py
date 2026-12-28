from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PARAM = ROOT / "config" / "param-openmw-wp890-hardware.xml"
STAGE_TOOL = ROOT / "tools" / "stage_legal_triangle_hardware_wp890.py"
PACKAGER = ROOT / "scripts" / "package-legal-triangle-hardware-wp890.sh"
INSTRUCTIONS = ROOT / "docs" / "wp890-hardware-visible-world-check.md"
REPORT = ROOT / "reports" / "dependencies" / "wp890-hardware-visible-world-handoff.json"


class HardwareVisibleWorldEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.param = PARAM.read_text(encoding="utf-8")
        cls.stage_tool = STAGE_TOOL.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")
        cls.instructions = INSTRUCTIONS.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_package_identity_is_unambiguous(self) -> None:
        package = self.report["package"]
        self.assertIn("OpenMW PS3 WP890 WORLD HW", self.param)
        self.assertIn("01.70", self.param)
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(package["bytes"], 21016176)
        self.assertEqual(
            package["sha256"],
            "45078a84a60ff492b02bf492ae970f31940e1664a4a533dcad1c2b696ce508c9",
        )
        self.assertFalse(package["base_package_required_first"])

    def test_generated_payload_includes_empty_kf_containers(self) -> None:
        self.assertIn('"USRDIR/smoke/meshes/base_anim.kf"', self.stage_tool)
        self.assertIn('"USRDIR/smoke/meshes/xbase_anim.1st.kf"', self.stage_tool)
        self.assertIn("geometry-free NIF", self.stage_tool)
        self.assertIn("expected_manifest_sha256", self.packager)
        self.assertIn("--expected-files 361", self.packager)
        self.assertIn("--expected-directories 64", self.packager)

    def test_package_forbids_bethesda_content(self) -> None:
        package = self.report["package"]
        self.assertFalse(package["bethesda_or_third_party_content"])
        self.assertIn("--forbid-path /USRDIR/openmw/Morrowind.esm", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Tribunal.esm", self.packager)
        self.assertIn("--forbid-path /USRDIR/openmw/Bloodmoon.esm", self.packager)
        self.assertFalse(package["bethesda_or_third_party_content"])

    def test_exact_final_package_stage_passed(self) -> None:
        final_run = self.report["passing_runs"][1]
        self.assertEqual(final_run["input"], "exact final package stage")
        self.assertTrue(final_run["passed"])
        self.assertTrue(final_run["interior_change_observed"])
        self.assertTrue(final_run["cell_activation_observed"])
        self.assertTrue(final_run["process_alive_after_grace"])
        self.assertEqual(final_run["present_stage_sequence"], "1,2,3,4")
        self.assertGreater(final_run["world_draws"], 0)
        self.assertGreater(final_run["geometry_uploads"], 0)
        self.assertEqual(final_run["fatal_lines"], 0)

    def test_physical_geometry_is_pending_but_candidate_is_retired(self) -> None:
        prior = self.report["physical_observation_before_wp890"]
        self.assertFalse(prior["in_game_geometry_seen"])
        self.assertTrue(prior["automated_draw_markers_are_not_counted_as_visible_geometry"])
        self.assertFalse(self.report["verification"]["hardware_test_needed"])
        self.assertTrue(self.report["verification"]["hardware_test_superseded"])
        self.assertFalse(self.report["verification"]["hardware_test_completed"])
        self.assertIn("Do not use WP-890", self.instructions)
        self.assertIn("superseded by WP-891", self.instructions)


if __name__ == "__main__":
    unittest.main()
