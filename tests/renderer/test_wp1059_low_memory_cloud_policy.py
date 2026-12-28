from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"


class LowMemoryCloudPolicyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE.read_text(encoding="utf-8")

    def test_checks_memory_before_cloud_resource_lowering(self) -> None:
        policy = self.source.index("bool wp1002CloudPassSuppressed()")
        filter_call = self.source.index("wp1002CloudPassSuppressed())", policy)
        texture_lowering = self.source.index("ensureTexture(", filter_call)
        self.assertLess(filter_call, texture_lowering)
        self.assertIn("queryPs3CloudMemory", self.source[policy:filter_call])

    def test_suppresses_one_megabyte_cloud_texture_below_two_megabytes(self) -> None:
        self.assertIn(
            "Ps3LowMemoryCloudFloorBytes\n            = 2U * 1024U * 1024U",
            self.source,
        )
        self.assertIn(
            "Ps3CloudTextureBytes\n            = 1024U * 1024U",
            self.source,
        )
        self.assertIn("memory.available >= Ps3LowMemoryCloudFloorBytes", self.source)

    def test_records_that_repeated_allocation_is_avoided(self) -> None:
        self.assertIn("OPENMW_PS3_LOW_MEMORY_CLOUD_POLICY", self.source)
        self.assertIn("repeated_allocation_attempt=0", self.source)

    def test_keeps_explicit_cloud_suppression_control(self) -> None:
        self.assertIn("Wp1002SuppressCloudsSentinelPath", self.source)
        self.assertIn("OPENMW_PS3_WP1002_SKY_PASS_FILTER", self.source)


if __name__ == "__main__":
    unittest.main()
