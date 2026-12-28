from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays" / "openmw-0.51.0" / "wp885-ps3-key-map-substages.patch"


class Ps3KeyMapSubstagePatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PATCH.read_text(encoding="utf-8")

    def test_patch_is_ps3_only_and_allocation_light(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.text)
        self.assertIn("lv2syscall1(352", self.text)
        self.assertIn("OPENMW_PS3_KEY_MAP_MEMORY", self.text)
        self.assertNotIn("std::string(", self.text)

    def test_reports_key_counts_and_reserve_boundary(self) -> None:
        for marker in (
            '"count_ready"',
            '"header_ready"',
            '"reserve_before"',
            '"reserve_ready"',
            '"read_ready"',
            "count=%u",
            "interpolation=%u",
            "element_bytes=%u",
        ):
            self.assertIn(marker, self.text)

    def test_only_keyframe_data_opts_into_named_map_telemetry(self) -> None:
        for key_map in (
            '"rotations"',
            '"x_rotations"',
            '"y_rotations"',
            '"z_rotations"',
            '"translations"',
            '"scales"',
        ):
            self.assertIn(key_map, self.text)
        self.assertIn("const char* ps3TelemetryMap = nullptr", self.text)


if __name__ == "__main__":
    unittest.main()
