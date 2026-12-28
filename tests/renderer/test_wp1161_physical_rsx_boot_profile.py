from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Wp1161PhysicalRsxBootProfileTest(unittest.TestCase):
    def test_restores_last_pre_wp962_openmw_context_profile(self) -> None:
        source = (
            ROOT / "platform/ps3/rsx/RsxContext.hpp"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "ContextCommandBufferBytes\n        = 1024U * 1024U", source
        )
        self.assertIn(
            "ContextHostMemoryBytes\n        = 2U * 1024U * 1024U", source
        )
        self.assertIn("SYS_MEMORY_PAGE_SIZE_1M", source)

    def test_restored_profile_remains_in_the_current_physical_trace(self) -> None:
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        self.assertIn("return 1163;", source)
        self.assertIn(
            "OPENMW_PS3_PREGAME_GATE schema=3 build=1163", source
        )
        for field in (
            "display_stage=%s",
            "native_result=%d",
            "command_bytes=%u",
            "host_bytes=%u",
        ):
            self.assertIn(field, source)
        self.assertIn("result.displayStage", source)
        self.assertIn("result.displayNativeResult", source)

    def test_wp1160_hardware_result_is_archived_exactly(self) -> None:
        evidence = (
            ROOT
            / "reports/runtime/wp1160-v1.94-hardware-xmb-0001"
            / "openmw_ps3_wp1143_installed_runtime_root.txt"
        ).read_text(encoding="utf-8")
        self.assertIn("build=1159 phase=4 status=2", evidence)
        self.assertIn("display=0 rsx=0 config=1 core=0", evidence)
        self.assertIn("frames=0", evidence)


if __name__ == "__main__":
    unittest.main()
