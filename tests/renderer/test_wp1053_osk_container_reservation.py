from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp1053-reserve-osk-container-at-sdl-init.patch"
)
BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"
BASELINE_TTY = (
    ROOT
    / "reports"
    / "runtime"
    / "wp1052-owned-goty-canonical-new-game-rpcs3-0004"
    / "TTY.log"
)


class OskContainerReservationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_localizes_late_container_exhaustion(self) -> None:
        self.assertIn(
            "WP610_OSK_OPEN_FAILED PSL1GHT OSK memory container failed: 80010004",
            self.baseline,
        )
        self.assertIn("Loading cell Imperial Prison Ship", self.baseline)

    def test_sdl_init_reserves_after_keyboard_detection_is_initialized(self) -> None:
        begin = self.overlay.index(" PSL1GHT_InitSysEvent(_THIS)")
        body = self.overlay[begin:]
        keyboard = body.index("PSL1GHT_InitKeyboard(_this)")
        physical_gate = body.index("PSL1GHT_HasPhysicalKeyboard(_this)")
        reserve = body.index("PSL1GHT_ReserveOskContainer()")
        self.assertLess(keyboard, physical_gate)
        self.assertLess(physical_gate, reserve)
        self.assertIn("stage=reserve_failed", body)
        self.assertIn("stage=physical_keyboard_skip", body)

    def test_reservation_is_bounded_to_preserve_single_player_audio_headroom(self) -> None:
        self.assertIn(
            "#define PSL1GHT_OSK_CONTAINER_BYTES (2 * 1024 * 1024)",
            self.overlay,
        )
        self.assertIn(
            "#define PSL1GHT_OSK_CONTAINER_BYTES (2 * 1024 * 1024)",
            self.builder,
        )

    def test_begin_preserves_and_retries_the_reserved_container(self) -> None:
        begin = self.overlay.index(" PSL1GHT_BeginOsk(_THIS)")
        end = self.overlay.index("@@ -174,14 +216,6", begin)
        body = self.overlay[begin:end]
        self.assertIn("reservedContainer = oskState.container", body)
        self.assertIn("reservedContainerValid = oskState.containerValid", body)
        self.assertIn("SDL_zero(oskState)", body)
        self.assertIn("oskState.container = reservedContainer", body)
        self.assertIn("PSL1GHT_ReserveOskContainer() < 0", body)

    def test_unload_reuses_container_and_quit_destroys_it(self) -> None:
        self.assertIn('"stage=reusable\\n"', self.overlay)
        release = self.overlay.index(" PSL1GHT_ReleaseOsk(void)")
        begin = self.overlay.index(" PSL1GHT_BeginOsk(_THIS)")
        release_body = self.overlay[release:begin]
        added_release_lines = "\n".join(
            line[1:] for line in release_body.splitlines() if line.startswith("+")
        )
        self.assertNotIn("sysMemContainerDestroy", added_release_lines)
        self.assertIn("PSL1GHT_DestroyOskContainer();", self.overlay)
        self.assertIn("stage=destroyed", self.overlay)

    def test_builder_applies_and_verifies_wp1053_overlay(self) -> None:
        self.assertIn("wp1053-reserve-osk-container-at-sdl-init.patch", self.builder)
        self.assertIn("apply_overlay 'WP-1053 early reusable OSK container'", self.builder)
        self.assertIn("OPENMW_PS3_WP1053_OSK_CONTAINER schema=1", self.builder)
        self.assertIn("PSL1GHT_DestroyOskContainer();", self.builder)


if __name__ == "__main__":
    unittest.main()
