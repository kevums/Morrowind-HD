from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp840-ps3-compact-ref-count-index.patch"


class Wp840Ps3CompactRefCountIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_compaction_is_ps3_only_and_one_shot(self) -> None:
        self.assertIn("mCompactRefCount", self.patch)
        self.assertIn("bool mRefCountReady = false;", self.patch)
        self.assertIn("if (mRefCountReady)", self.patch)
        self.assertIn("mRefCountReady = true;", self.patch)

    def test_build_map_is_released_after_key_marking(self) -> None:
        key_mark = self.patch.index("ESM::Miscellaneous::Key")
        capture = self.patch.index("mCompactRefCount.assign(", key_mark)
        release = self.patch.index("decltype(mRefCount)().swap(mRefCount);", capture)
        self.assertLess(key_mark, capture)
        self.assertLess(capture, release)

    def test_runtime_lookup_preserves_exact_counts(self) -> None:
        self.assertIn("std::sort(mCompactRefCount.begin()", self.patch)
        self.assertIn("std::lower_bound(mCompactRefCount.begin()", self.patch)
        self.assertIn("it->first != id", self.patch)
        self.assertIn("return it->second;", self.patch)


if __name__ == "__main__":
    unittest.main()
