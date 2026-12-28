import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
HEADER = ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp"
SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
BRIDGE = ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"


class BoundedResourceCacheLookupContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.header = HEADER.read_text(encoding="utf-8")
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.bridge = BRIDGE.read_text(encoding="utf-8")

    def test_capacity_remains_unchanged(self):
        self.assertIn("MaxGeometryResidents = 4096", self.header)
        self.assertIn("MaxTextureResidents = 2048", self.header)

    def test_lookup_tracks_populated_prefixes(self):
        self.assertIn("mGeometryScanLength = 0", self.header)
        self.assertIn("mTextureScanLength = 0", self.header)
        self.assertIn(
            "index < mGeometryScanLength", self.source
        )
        self.assertIn(
            "index < mTextureScanLength", self.source
        )
        self.assertNotIn("for (GeometryEntry& entry : mGeometry)", self.source)
        self.assertNotIn("for (TextureEntry& entry : mTextures)", self.source)

    def test_cache_full_and_hole_reuse_are_preserved(self):
        self.assertIn(
            "destination == nullptr && mGeometryScanLength < mGeometry.size()",
            self.source,
        )
        self.assertIn(
            "destination == nullptr && mTextureScanLength < mTextures.size()",
            self.source,
        )
        self.assertGreaterEqual(
            self.source.count("skip(ResourceLowerStatus::CacheFull)"), 2
        )

    def test_clear_releases_only_populated_prefix_and_resets_it(self):
        clear = self.source.split(
            "void OsgNativeResourceSink::clear()", 1
        )[1]
        self.assertIn("index < mGeometryScanLength", clear)
        self.assertIn("index < mTextureScanLength", clear)
        self.assertIn("mGeometryScanLength = 0", clear)
        self.assertIn("mTextureScanLength = 0", clear)

    def test_lookup_work_is_observable(self):
        self.assertIn("geometryLookupSlots", self.header)
        self.assertIn("geometryLookupMaximumSpan", self.header)
        self.assertIn("textureLookupSlots", self.header)
        self.assertIn("textureLookupMaximumSpan", self.header)
        self.assertIn("++mStats.geometryLookupSlots", self.source)
        self.assertIn("++mStats.textureLookupSlots", self.source)
        self.assertIn(
            "OPENMW_PS3_NATIVE_RESOURCE_CACHE schema=1", self.bridge
        )
        self.assertIn("bounded_prefix=1", self.bridge)


if __name__ == "__main__":
    unittest.main()
