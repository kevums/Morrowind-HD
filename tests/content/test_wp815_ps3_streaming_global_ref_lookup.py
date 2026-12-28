from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp815-ps3-streaming-global-ref-lookup.patch"


class Wp815Ps3StreamingGlobalRefLookupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_streaming_lookup_is_ps3_only(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("ESM::Cell::probeNextRef(*reader, id", self.patch)
        self.assertNotIn("mIds.push_back", self.patch)
        self.assertNotIn("CellStore probe", self.patch)

    def test_probe_compares_reader_buffer_without_interning_ref_ids(self) -> None:
        self.assertIn('if (esm.isNextSub("NAME"))', self.patch)
        self.assertIn("matches = id == esm.getHStringView();", self.patch)
        self.assertIn("skipLoadCellRefData(esm, deleted);", self.patch)
        self.assertNotIn("getHNORefId", self.patch)
        self.assertNotIn("RefId::stringRefId", self.patch)

    def test_probe_preserves_deleted_and_moved_reference_filtering(self) -> None:
        self.assertIn("isDeleted = true;", self.patch)
        self.assertIn("if (!matches || deleted || moved)", self.patch)
        self.assertIn("cell.mMovedRefs.begin(), cell.mMovedRefs.end(), refNum", self.patch)
        self.assertIn("for (const auto& [ref, deleted] : cell.mLeasedRefs)", self.patch)

    def test_sentinel_gated_lookup_telemetry_records_memory_and_residency(self) -> None:
        self.assertIn("ps3StreamingTelemetryEnabled()", self.patch)
        self.assertIn("/app_home/openmw/wp810-content-memory.enabled", self.patch)
        self.assertIn("OPENMW_PS3_STREAMING_REF schema=1", self.patch)
        self.assertIn('reportPs3StreamingLookup("begin"', self.patch)
        self.assertIn('reportPs3StreamingLookup("found_exterior"', self.patch)
        self.assertIn('reportPs3StreamingLookup("found_interior"', self.patch)
        self.assertIn('reportPs3StreamingLookup("missing"', self.patch)
        self.assertIn("ESM::StringRefId::totalCount()", self.patch)
        self.assertIn("persistent_cells=%u string_ids=%u", self.patch)
        self.assertNotIn("persistent_cells=%zu", self.patch)

    def test_nonmatching_cells_are_rejected_before_persistent_insertion(self) -> None:
        self.assertEqual(self.patch.count("containsRefIdWithoutCaching(*iter"), 3)
        exterior_probe = self.patch.index(
            "if (!containsRefIdWithoutCaching(*iter, mReaders, name))"
        )
        persistent_insert = self.patch.index(
            "Ptr ptr = getPtrAndCache(name, insertCellStore(*iter));",
            exterior_probe,
        )
        self.assertLess(exterior_probe, persistent_insert)

    def test_matching_cells_enter_the_narrow_partial_materialization_scope(self) -> None:
        self.assertEqual(
            self.patch.count("Ptr ptr = getPtrAndCache(name, insertCellStore(*iter));"),
            2,
        )
        self.assertIn("CellStore& cellStore = getOrInsertCellStore(*iter);", self.patch)
        self.assertIn("Ps3StreamingGlobalLookupScope streamingLookupScope", self.patch)
        self.assertIn("isPs3StreamingGlobalLookupActive()", self.patch)

    def test_partial_lookup_materializes_only_the_target_and_plugin_overrides(self) -> None:
        self.assertIn("mState == CellStore::State_Unloaded", self.patch)
        self.assertIn("if (ref.mRefID != id && !tracked)", self.patch)
        self.assertIn("trackedRefNums.push_back(ref.mRefNum)", self.patch)
        self.assertIn("requestMergedRefsUpdate();", self.patch)
        self.assertNotIn("mState = CellStore::State_Preloaded", self.patch)

    def test_later_full_load_preserves_partially_materialized_runtime_state(self) -> None:
        self.assertIn(
            "refNumToID.try_emplace(ref.mRef.getRefNum(), ESM::RefId())",
            self.patch,
        )
        self.assertIn("if (it->second.empty())", self.patch)
        self.assertIn("// Keep its runtime enable/disable state", self.patch)


if __name__ == "__main__":
    unittest.main()
