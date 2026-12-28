import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "04fdee389504805d69314398b6ecd4b44a44d5d2ae55d0609a028571bff13d3f"
EBOOT_SHA256 = "14713be247c6eafbef4759d3e6b93feaccbb95914d69bb52cbee39d59cbc9e01"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class ResourceFrontCacheContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.header = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp").read_text(
            encoding="utf-8"
        )
        cls.source = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1212-resource-front-cache.json").read_text(
                encoding="utf-8"
            )
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1212-resource-front-cache-rpcs3-0001/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage = ROOT / (
            "artifacts/diagnostics/"
            "wp1212-resource-front-cache-hardware-save-safe/stage"
        )

    def test_front_cache_is_small_and_bounded(self) -> None:
        self.assertIn("GeometryFrontSlots = 8192", self.header)
        self.assertIn("TextureFrontSlots = 4096", self.header)
        self.assertIn(
            "std::array<std::uint16_t, GeometryFrontSlots> mGeometryFront",
            self.header,
        )
        self.assertIn(
            "std::array<std::uint16_t, TextureFrontSlots> mTextureFront",
            self.header,
        )

    def test_front_hits_are_strongly_validated_before_return(self) -> None:
        geometry_fast_path = self.source.split(
            "const std::uint16_t frontReference = mGeometryFront[frontSlot]", 1
        )[1].split("GeometryEntry* destination", 1)[0]
        for key in (
            "entry.geometry.get() == draw.geometry",
            "entry.primitives.get() == draw.primitives",
            "entry.positions.get() == draw.positions",
            "entry.normals.get() == draw.normals",
            "entry.texCoords.get() == draw.texCoords",
            "entry.colors.get() == draw.colors",
            "entry.modifiedCounts == modifiedCounts",
        ):
            self.assertIn(key, geometry_fast_path)

        texture_fast_path = self.source.split(
            "const std::uint16_t frontReference = mTextureFront[frontSlot]", 1
        )[1].split("TextureEntry* destination", 1)[0]
        self.assertIn("entry.image.get() == image", texture_fast_path)
        self.assertIn(
            "entry.modifiedCount == plan.imageModifiedCount", texture_fast_path
        )

    def test_collision_or_stale_slot_falls_back_to_authoritative_scan(self) -> None:
        self.assertLess(
            self.source.index("GeometryEntry* destination"),
            self.source.index(
                "for (std::size_t index = 0; index < mGeometryScanLength; ++index)"
            ),
        )
        texture_start = self.source.index(
            "bool OsgNativeResourceSink::ensureTexture"
        )
        self.assertLess(
            self.source.index("TextureEntry* destination", texture_start),
            self.source.index(
                "for (std::size_t index = 0; index < mTextureScanLength; ++index)",
                texture_start,
            ),
        )
        self.assertIn("mGeometryFront.fill(0)", self.source)
        self.assertIn("mTextureFront.fill(0)", self.source)

    def test_runtime_marker_reports_front_cache_effectiveness(self) -> None:
        self.assertIn("validated_front_cache=1", self.bridge)
        self.assertIn("geometry_front_lookups=%u", self.bridge)
        self.assertIn("geometry_front_hits=%u", self.bridge)
        self.assertIn("texture_front_lookups=%u", self.bridge)
        self.assertIn("texture_front_hits=%u", self.bridge)
        self.assertIn("wp1211PhaseTimingEnabled", self.bridge)

    def test_rpcs3_exercises_fast_path_without_coverage_regression(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["resource_front_cache_gate_passed"])
        self.assertEqual(self.runtime["geometry_front_lookups"], 182)
        self.assertEqual(self.runtime["geometry_front_hits"], 175)
        self.assertGreater(self.runtime["geometry_front_hit_rate"], 0.95)
        self.assertEqual(self.runtime["texture_front_lookups"], 182)
        self.assertEqual(self.runtime["texture_front_hits"], 175)
        self.assertGreater(self.runtime["texture_front_hit_rate"], 0.96)
        self.assertEqual(self.runtime["paged_object_instances_observed"], 108)
        self.assertEqual(self.runtime["stereo_ui_submission_reduction_fraction"], 0.5)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_verified_package_is_save_safe_and_content_free(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26512512)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.24")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertEqual(
            sha256_file(self.stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256
        )
        self.assertEqual(list(self.stage.rglob("*.omwsave")), [])
        self.assertFalse(
            (self.stage / "USRDIR/openmw/wp1211-world-phase-timing.enabled").exists()
        )
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in self.stage.rglob("*")
                if path.is_file()
            )
        )

    def test_report_does_not_overclaim_physical_performance(self) -> None:
        boundary = self.report["performance_claim_boundary"]
        self.assertFalse(boundary["hardware_frame_rate_improvement_claimed"])
        self.assertFalse(boundary["hardware_loading_time_improvement_claimed"])
        self.assertIn("pending", self.report["physical_acceptance"]["status"])


if __name__ == "__main__":
    unittest.main()
