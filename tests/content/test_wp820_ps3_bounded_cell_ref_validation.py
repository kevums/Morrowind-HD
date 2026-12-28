from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp820-ps3-bounded-cell-ref-validation.patch"


class Wp820Ps3BoundedCellRefValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_bounded_scan_is_ps3_only(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("#else", self.patch)
        self.assertIn("Misc::forEachUnique(refs.rbegin()", self.patch)

    def test_buffers_are_reused_and_cleared_for_each_cell(self) -> None:
        self.assertIn("const auto countCellRefs", self.patch)
        self.assertIn("refs.clear();", self.patch)
        self.assertIn("refIDs.clear();", self.patch)
        self.assertEqual(self.patch.count("countCellRefs(*it);"), 2)

    def test_per_cell_path_preserves_override_and_deletion_rules(self) -> None:
        self.assertIn("std::stable_sort(refs.begin(), refs.end(), lessByRefNum)", self.patch)
        self.assertIn("value.mRefID != deletedRefID", self.patch)
        self.assertIn("++mRefCount[std::move(refId)]", self.patch)
        self.assertIn("readRefs(cell, refs, refIDs, keyIDs, readers)", self.patch)


if __name__ == "__main__":
    unittest.main()
