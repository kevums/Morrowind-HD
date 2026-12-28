from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp835-ps3-compact-static-id-index.patch"


class Wp835Ps3CompactStaticIdIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_compact_index_is_ps3_only(self) -> None:
        self.assertIn("using StaticIdIndex = std::vector", self.patch)
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("#else", self.patch)
        self.assertIn("IDMap mStaticIds;", self.patch)

    def test_static_lookups_use_sorted_binary_search(self) -> None:
        self.assertIn("std::lower_bound(index.begin(), index.end(), id", self.patch)
        self.assertIn("std::sort(mStoreImp->mStaticIds.begin()", self.patch)
        self.assertIn("findStaticId(mStoreImp->mStaticIds, id)", self.patch)
        self.assertIn("findStaticId(mStoreImp->mStaticIds, record)", self.patch)

    def test_full_hash_is_released_after_static_capture(self) -> None:
        capture = self.patch.index("mStoreImp->mStaticIds.assign(")
        release = self.patch.index("IDMap().swap(mStoreImp->mIds);", capture)
        setup_done = self.patch.index("mIsSetUpDone = true;", release)
        self.assertLess(capture, release)
        self.assertLess(release, setup_done)

    def test_dynamic_semantics_survive_clear_and_save_load_rebuild(self) -> None:
        self.assertEqual(self.patch.count("IDMap().swap(mStoreImp->mIds);"), 2)
        self.assertIn("movePlayerRecord();", self.patch)
        self.assertIn("if (mIsSetUpDone && findStaticId", self.patch)
        self.assertIn("mStoreImp->mIds[record] = recordType;", self.patch)
        self.assertIn("if (it != mStoreImp->mIds.end())", self.patch)


if __name__ == "__main__":
    unittest.main()
