import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class BoundedDistantTerrainContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1195-ps3-bounded-distant-terrain.patch"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_distant_terrain_hardware_wp1195.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-distant-terrain-rpcs3-wp1195.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1195-bounded-distant-terrain.json").read_text(
                encoding="utf-8"
            )
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1195-ps3-distant-terrain-rpcs3-0005/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT / "artifacts/diagnostics/wp1195-distant-terrain-hardware-save-safe"
        )

    def test_ps3_leaf_size_is_bounded_without_changing_desktop(self) -> None:
        self.assertIn("OPENMW_PS3_BOUNDED_DISTANT_TERRAIN", self.patch)
        self.assertIn("return 1.f;", self.patch)
        self.assertIn(
            "return ESM::isEsm4Ext(worldspace) ? 1 / 2.f : 1 / 8.f;",
            self.patch,
        )
        self.assertIn("OPENMW_PS3_WP1195_DISTANT_TERRAIN_TREE", self.patch)
        self.assertIn("OPENMW_PS3_WP1195_DISTANT_TERRAIN_VIEW", self.patch)

    def test_production_profile_uses_the_proven_non_composite_route(self) -> None:
        for setting in (
            "viewing distance = 12288",
            "distant terrain = true",
            "lod factor = 0.5",
            "vertex lod mod = -1",
            "composite map level = 8",
            "object paging = false",
            "water culling = true",
        ):
            self.assertIn(setting, self.stager)
        self.assertIn('"composite_maps_enabled": False', self.stager)

    def test_runtime_gate_requires_land_resources_and_memory_floor(self) -> None:
        self.assertIn("maximumRenderingChildren -gt 0", self.runner)
        self.assertIn("terrainBaseSubmitted -gt 0", self.runner)
        self.assertIn("12582912", self.runner)
        self.assertTrue(self.runtime["passed"])
        self.assertGreater(self.runtime["maximum_distant_terrain_rendering_children"], 0)
        self.assertGreater(self.runtime["terrain_base_resource_submitted"], 0)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["cell_enomem_lines"], 0)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_rpc_visual_classification_confirms_land_water_and_objects(self) -> None:
        self.assertTrue(self.runtime["visual_land_present"])
        self.assertTrue(self.runtime["visual_water_present"])
        self.assertTrue(self.runtime["visual_distant_objects_present"])
        self.assertFalse(self.runtime["visual_water_occludes_land"])
        self.assertTrue(self.runtime["visual_water_land_order_correct"])

    def test_hardware_stage_and_package_are_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.08")
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_game_data_included"])
        self.assertEqual(list((self.stage_root / "stage").rglob("*.omwsave")), [])
        verification = json.loads(
            (
                ROOT
                / "artifacts/updates/wp1195-v2.08-distant-terrain-land-fix-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 397)
        self.assertEqual(verification["items"], 460)


if __name__ == "__main__":
    unittest.main()
