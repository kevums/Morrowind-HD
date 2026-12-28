from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1062-ps3-interior-transition-reclaim.patch"
)


class InteriorTransitionReclaimTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.added = "\n".join(
            line[1:]
            for line in cls.overlay.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )

    def test_reclaims_departed_resources_before_destination_load(self) -> None:
        unload = self.overlay.index("assert(mActiveCells.empty())")
        native = self.overlay.index("clearNativeWorldResourceCache", unload)
        view = self.overlay.index("clearTerrainViewCache", unload)
        unrefs = self.overlay.index("flushUnrefQueueAndWait", unload)
        cache = self.overlay.index("getResourceSystem()->clearCache()", unload)
        trim = self.overlay.index("malloc_trim(0)", unload)
        destination = self.overlay.index("loadingListener->setProgressRange", unload)
        self.assertLess(unload, native)
        self.assertLess(native, view)
        self.assertLess(view, unrefs)
        self.assertLess(unrefs, cache)
        self.assertLess(cache, trim)
        self.assertLess(trim, destination)

    def test_suspends_and_resumes_music_across_loading(self) -> None:
        self.assertIn("suspendMusicForLoading", self.added)
        self.assertIn("resumeMusicAfterLoading", self.added)
        self.assertIn("OPENMW_PS3_INTERIOR_MUSIC_RESUME", self.added)

    def test_emits_memory_and_resource_evidence(self) -> None:
        for field in (
            "OPENMW_PS3_INTERIOR_TRANSITION_RECLAIM",
            "geometry_residents=%u",
            "texture_residents=%u",
            "view_entries=%llu",
            "unrefs_flushed=%llu",
            "before_available=%u",
            "after_available=%u",
            "released=%u",
        ):
            self.assertIn(field, self.added)

    def test_does_not_reduce_destination_content(self) -> None:
        for forbidden in (
            "skipNpc",
            "skipStatic",
            "maximumInteriorReferences",
            "suppressInteriorGeometry",
            "suppressInteriorTextures",
        ):
            self.assertNotIn(forbidden, self.added)


if __name__ == "__main__":
    unittest.main()
