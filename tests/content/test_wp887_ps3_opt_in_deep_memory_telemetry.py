from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PATCH = ROOT / "overlays" / "openmw-0.51.0" / "wp887-ps3-opt-in-deep-memory-telemetry.patch"


class Ps3OptInDeepMemoryTelemetryPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PATCH.read_text(encoding="utf-8")

    def test_all_five_deep_telemetry_sites_require_opt_in_macro(self) -> None:
        guard = "+#if defined(__PSL1GHT__) && defined(OPENMW_PS3_DEEP_MEMORY_TELEMETRY)"
        self.assertEqual(self.text.count(guard), 5)

    def test_gates_only_diagnostic_helpers(self) -> None:
        for helper in (
            "Ps3AnimSourceMemoryInfo",
            "Ps3NpcRebuildMemoryInfo",
            "Ps3NifParseMemoryInfo",
            "reportPs3KeyMapMemory",
            "Ps3KeyframeMemoryInfo",
        ):
            self.assertIn(helper, self.text)
        self.assertNotIn("struct KeyT<osg::Quat>", self.text)

    def test_view_change_scope_remains_available_without_telemetry(self) -> None:
        self.assertEqual(self.text.count("+    bool sPs3NpcRebuildTelemetryActive = false;"), 1)
        self.assertEqual(self.text.count("+    class Ps3NpcRebuildTelemetryScope"), 1)

    def test_no_build_flag_enables_deep_telemetry_by_default(self) -> None:
        self.assertNotIn("-DOPENMW_PS3_DEEP_MEMORY_TELEMETRY", self.text)
        self.assertNotIn("#define OPENMW_PS3_DEEP_MEMORY_TELEMETRY", self.text)


if __name__ == "__main__":
    unittest.main()
