from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ProgramFrontCacheContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.header = (
            ROOT / "platform/ps3/osg/OsgProgramPermutation.hpp"
        ).read_text(encoding="utf-8")
        cls.source = (
            ROOT / "platform/ps3/osg/OsgProgramPermutation.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-world-phase-timing-rpcs3-wp1211.ps1"
        ).read_text(encoding="utf-8")
        cls.host_test = (
            ROOT / "tests/renderer/test_osg_program_permutation.cpp"
        ).read_text(encoding="utf-8")

    def test_front_index_is_small_fixed_and_allocation_free(self) -> None:
        self.assertIn("FrontSlots = 512", self.header)
        self.assertIn(
            "std::array<std::uint16_t, FrontSlots> mFront", self.header
        )
        self.assertNotIn("std::vector<std::uint16_t> mFront", self.header)

    def test_front_hit_is_strongly_validated_before_return(self) -> None:
        fast = self.source.split(
            "const std::uint16_t frontReference = mFront[frontSlot]", 1
        )[1].split("std::uint32_t lookupSpan", 1)[0]
        self.assertIn("entry.occupied && entry.program.get() == program", fast)
        self.assertIn("sameSignature(entry, *program, state)", fast)
        self.assertIn("++mStats.frontHits", fast)
        self.assertIn("cached.cacheHit = true", fast)

    def test_collision_falls_back_and_rebinds_front_slot(self) -> None:
        scan = self.source.split("std::uint32_t lookupSpan", 1)[1].split(
            "++mStats.misses", 1
        )[0]
        self.assertIn("for (std::size_t index = 0;", scan)
        self.assertIn("if (index == frontIndex)", scan)
        self.assertIn("mFront[frontSlot]", scan)
        self.assertIn("if (!entry.occupied)", scan)
        self.assertIn("destination = &entry", scan)

    def test_insert_and_clear_keep_front_index_coherent(self) -> None:
        self.assertIn(
            "mFront[frontSlot]\n            = static_cast<std::uint16_t>(destinationIndex + 1U)",
            self.source,
        )
        clear = self.source.split("void ProgramPermutationCache::clear", 1)[1]
        self.assertIn("mFront.fill(0)", clear)

    def test_host_test_requires_one_slot_hot_hits(self) -> None:
        self.assertIn(
            "deepest resident program hit examines exactly one direct-map slot",
            self.host_test,
        )
        self.assertIn("cache.stats().lookupSlots == Iterations + 1", self.host_test)

    def test_runtime_marker_and_parser_account_program_hits(self) -> None:
        for marker in (
            "program_lookups=%llu",
            "program_hits=%llu",
            "program_lookup_slots=%llu",
            "program_front_lookups=%llu",
            "program_front_hits=%llu",
        ):
            self.assertIn(marker, self.bridge)
        self.assertIn(
            "(?:program_lookups=(?<programLookups>[0-9]+) ", self.runner
        )
        self.assertIn("program_front_hits", self.runner)


if __name__ == "__main__":
    unittest.main()
