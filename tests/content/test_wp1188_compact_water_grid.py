from __future__ import annotations

import unittest
import json
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1188CompactWaterGridTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (ROOT / "overlays/openmw-0.51.0/wp1188-ps3-compact-water-grid.patch").read_text(
            encoding="utf-8"
        )
        cls.applier = (ROOT / "scripts/apply-openmw-compact-water-grid-wp1188.sh").read_text(
            encoding="utf-8"
        )
        cls.builder = (ROOT / "scripts/build-openmw-compact-water-grid-wp1188.sh").read_text(
            encoding="utf-8"
        )
        cls.helper = (ROOT / "scripts/wp1188-vgamepad-load-feedback.py").read_text(
            encoding="utf-8"
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1188-compact-water-grid.json").read_text(encoding="utf-8")
        )

    def test_exact_grid_contract_is_checked_before_mutation(self) -> None:
        self.assertIn("segments * segments != quadCount", self.patch)
        self.assertIn("position_uv_discontinuity", self.patch)
        self.assertIn("exact_position_uv_reuse=1", self.patch)
        self.assertLess(self.patch.index("if (!exactReuse)"), self.patch.index("geometry.setVertexArray(compactPositions)"))

    def test_source_grid_compacts_to_shared_vertices(self) -> None:
        self.assertIn("const unsigned int compactVertexCount = (segments + 1) * (segments + 1);", self.patch)
        self.assertIn("geometry.setVertexArray(compactPositions);", self.patch)
        self.assertIn("geometry.setTexCoordArray(0, compactTexCoords);", self.patch)
        self.assertIn("normals->resize(compactVertexCount", self.patch)

    def test_triangle_topology_and_u16_contract_are_preserved(self) -> None:
        self.assertIn("new osg::DrawElementsUShort(osg::PrimitiveSet::TRIANGLES)", self.patch)
        self.assertIn("indices->reserve(quadCount * 6);", self.patch)
        self.assertIn("compactVertexCount > 65535", self.patch)
        self.assertIn("indices->push_back(static_cast<unsigned short>(upperLeft));", self.patch)
        self.assertIn("indices->push_back(static_cast<unsigned short>(lowerLeft));", self.patch)
        self.assertIn("indices->push_back(static_cast<unsigned short>(lowerRight));", self.patch)

    def test_legacy_runtime_contract_and_new_measurement_are_both_emitted(self) -> None:
        self.assertIn('"refraction=0 ripples=0 vertices=%u indices=%u "', self.patch)
        self.assertIn("sourceVertexCount,", self.patch)
        self.assertIn("OPENMW_PS3_WP1188_COMPACT_WATER_GRID schema=1 prepared=1", self.patch)
        self.assertIn("source_attribute_bytes=%u compact_attribute_bytes=%u", self.patch)

    def test_applier_is_idempotent_and_scoped(self) -> None:
        self.assertIn("git -C \"${source_root}\" apply --reverse --check", self.applier)
        self.assertIn("wp1188-ps3-compact-water-grid.patch", self.applier)
        self.assertIn("apps/openmw/mwrender/water.cpp", self.applier)

    def test_builder_excludes_and_restores_parked_wp1183_sources(self) -> None:
        self.assertIn(".cache/wp1183-source-base", self.builder)
        self.assertIn("trap restore_parked EXIT", self.builder)
        self.assertIn("cmake --build", self.builder)
        self.assertIn("openmw-wp1188-raw.elf", self.builder)

    def test_load_helper_corrects_only_observed_focus_displacement(self) -> None:
        self.assertIn("new_game_position > load_position", self.helper)
        self.assertIn("XUSB_GAMEPAD_DPAD_DOWN", self.helper)
        self.assertIn("WP1188_LOAD_HELPER_CORRECTED", self.helper)

    def test_accepted_runtime_preserves_water_and_distant_natural_rendering(self) -> None:
        runtime = self.report["runtime"]
        self.assertEqual(runtime["save_reads"], 1)
        self.assertEqual(runtime["activations"], 45)
        self.assertEqual(runtime["far_activations"], 28)
        self.assertEqual(runtime["far_visible_scenery"], 28)
        self.assertEqual(runtime["final_residents"], 65)
        self.assertGreater(runtime["minimum_available_bytes"], 12 * 1024 * 1024)
        self.assertEqual(runtime["memory_blocked"], 0)
        self.assertEqual(runtime["enomem"], 0)
        self.assertEqual(runtime["bad_alloc"], 0)
        self.assertEqual(runtime["fatal"], 0)
        self.assertGreater(runtime["final_frame_world_nonblack"], 600000)

    def test_hardware_update_is_exact_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        path = ROOT / package["path"]
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_size, package["bytes"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), package["sha256"])
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["bethesda_game_data_included"])


if __name__ == "__main__":
    unittest.main()
