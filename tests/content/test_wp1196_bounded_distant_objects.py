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


class BoundedDistantObjectContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1196-ps3-bounded-object-paging.patch"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_distant_objects_hardware_wp1196.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-distant-objects-rpcs3-wp1196.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1196-bounded-distant-objects.json").read_text(
                encoding="utf-8"
            )
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1196-ps3-distant-objects-rpcs3-0002/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT / "artifacts/diagnostics/wp1196-distant-objects-hardware-save-safe"
        )

    def test_ps3_object_chunks_are_bounded_without_changing_desktop(self) -> None:
        self.assertIn("OPENMW_PS3_BOUNDED_OBJECT_PAGING", self.patch)
        self.assertIn("sPs3MaximumCandidateRefsPerChunk = 256", self.patch)
        self.assertIn("sPs3MaximumInstancesPerChunk = 64", self.patch)
        self.assertIn("sPs3MaximumTemplatesPerChunk = 32", self.patch)
        self.assertIn("sPs3MaximumVertexInstancesPerChunk = 131072", self.patch)
        self.assertIn("OPENMW_PS3_WP1196_OBJECT_CHUNK", self.patch)
        self.assertNotIn("%zu", self.patch)

    def test_hardware_profile_preserves_terrain_and_water(self) -> None:
        for setting in (
            "viewing distance = 16384",
            "distant terrain = true",
            "lod factor = 0.5",
            "vertex lod mod = -1",
            "composite map level = 8",
            "object paging = true",
            "object paging active grid = false",
            "object paging merge factor = 250",
            "object paging min size = 0.02",
            "water culling = true",
        ):
            self.assertIn(setting, self.stager)
        self.assertIn('"composite_maps_enabled": False', self.stager)

    def test_runtime_gate_requires_real_chunks_and_memory_floor(self) -> None:
        self.assertIn("totalAcceptedInstances -gt 0", self.runner)
        self.assertIn("objectChunksWithOutput -gt 0", self.runner)
        self.assertIn("terrainBaseSubmitted -gt 0", self.runner)
        self.assertIn("12582912", self.runner)
        self.assertTrue(self.runtime["passed"])
        self.assertGreater(self.runtime["object_chunk_markers"], 0)
        self.assertGreater(self.runtime["total_object_instances_accepted"], 0)
        self.assertGreater(self.runtime["object_chunks_with_output"], 0)
        self.assertGreater(self.runtime["terrain_base_resource_submitted"], 0)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["cell_enomem_lines"], 0)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_rpc_visual_classification_confirms_complete_exterior(self) -> None:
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
        self.assertEqual(package["version"], "02.09")
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_game_data_included"])
        self.assertEqual(list((self.stage_root / "stage").rglob("*.omwsave")), [])
        verification = json.loads(
            (
                ROOT
                / "artifacts/updates/wp1196-v2.09-bounded-distant-objects-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 398)
        self.assertEqual(verification["items"], 461)


if __name__ == "__main__":
    unittest.main()
