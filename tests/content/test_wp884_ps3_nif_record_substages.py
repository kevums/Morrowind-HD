from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays/openmw-0.51.0/wp884-ps3-nif-record-substages.patch"


class Ps3NifRecordSubstageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = PATCH.read_text(encoding="utf-8")

    def test_trace_is_ps3_only_and_base_animation_scoped(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn('mFilename.find("xbase_anim")', self.patch)
        self.assertIn("lv2syscall1(352", self.patch)
        self.assertNotIn("Log(Debug::Info)", self.patch)

    def test_record_count_and_reservation_are_visible(self) -> None:
        for stage in (
            "record_count_ready",
            "records_reserve_before",
            "records_reserve_ready",
        ):
            self.assertIn(stage, self.patch)

    def test_each_record_has_type_allocation_and_read_boundaries(self) -> None:
        for stage in (
            "record_begin",
            "record_type_ready",
            "record_alloc_ready",
            "record_read_before",
            "record_read_ready",
            "records_ready",
        ):
            self.assertIn(stage, self.patch)
        self.assertIn("index=%u count=%u type=%s", self.patch)


if __name__ == "__main__":
    unittest.main()
