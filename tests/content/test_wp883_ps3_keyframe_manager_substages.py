from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp883-ps3-keyframe-manager-substages.patch"


class Ps3KeyframeManagerSubstageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_trace_is_ps3_only_and_limited_to_base_animation_kfs(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn('find("xbase_anim")', self.patch)
        self.assertIn("lv2syscall1(352", self.patch)
        self.assertNotIn("Log(Debug::Info)", self.patch)

    def test_cache_hit_and_miss_are_distinguishable(self) -> None:
        self.assertIn('reportPs3KeyframeMemory(trace, "cache_hit")', self.patch)
        self.assertIn('reportPs3KeyframeMemory(trace, "cache_miss")', self.patch)

    def test_loader_throw_boundaries_are_complete(self) -> None:
        for before, ready in (
            ("holder_alloc_before", "holder_alloc_ready"),
            ("nif_file_alloc_before", "nif_file_alloc_ready"),
            ("reader_construct_before", "reader_construct_ready"),
            ("vfs_stream_before", "vfs_stream_ready"),
            ("reader_parse_before", "reader_parse_ready"),
            ("load_kf_before", "load_kf_ready"),
            ("cache_add_before", "cache_add_ready"),
        ):
            self.assertIn(before, self.patch)
            self.assertIn(ready, self.patch)
            self.assertLess(self.patch.index(before), self.patch.index(ready))


if __name__ == "__main__":
    unittest.main()
