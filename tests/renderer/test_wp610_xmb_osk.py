from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp610-xmb-osk-text-input.patch"
)
BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"
EVIDENCE = ROOT / "reports" / "dependencies" / "wp610-xmb-osk-text-input.json"
REPORT = ROOT / "reports" / "dependencies" / "wp610-xmb-osk-text-input.md"
README = ROOT / "README.md"


class XmbOskTextInputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.report = REPORT.read_text(encoding="utf-8")
        cls.readme = README.read_text(encoding="utf-8")

    def test_sdl_screen_keyboard_callbacks_use_the_ps3_osk(self) -> None:
        self.assertIn("+    return SDL_TRUE;", self.overlay)
        self.assertIn("PSL1GHT_BeginOsk(_this)", self.overlay)
        self.assertIn("PSL1GHT_EndOsk(_this)", self.overlay)
        self.assertIn("PSL1GHT_IsOskActive(_this)", self.overlay)
        self.assertNotIn(
            "+void PSL1GHT_ShowScreenKeyboard(_THIS, SDL_Window *window)\n+{\n+}",
            self.overlay,
        )

    def test_physical_keyboard_suppresses_osk_before_allocation(self) -> None:
        begin = self.overlay.index("+PSL1GHT_BeginOsk(_THIS)")
        end = self.overlay.index("+void\n+PSL1GHT_EndOsk", begin)
        body = self.overlay[begin:end]
        keyboard_gate = body.index("PSL1GHT_HasPhysicalKeyboard(_this)")
        state_reset = body.index("SDL_zero(oskState)")
        allocation = body.index("sysMemContainerCreate(&oskState.container")
        self.assertLess(keyboard_gate, state_reset)
        self.assertLess(keyboard_gate, allocation)
        self.assertIn("WP610_OSK_SKIPPED physical_keyboard=1", body)
        self.assertIn("ioKbGetInfo(&kbInfo)", self.overlay)
        self.assertIn("kbInfo.status[0] == 1", self.overlay)

    def test_osk_memory_is_bounded_and_allocated_on_demand(self) -> None:
        self.assertIn("PSL1GHT_OSK_TEXT_CAPACITY 256", self.overlay)
        self.assertIn(
            "PSL1GHT_OSK_UTF8_CAPACITY ((PSL1GHT_OSK_TEXT_CAPACITY * 4) + 1)",
            self.overlay,
        )
        self.assertIn("PSL1GHT_OSK_CONTAINER_BYTES (4 * 1024 * 1024)", self.overlay)
        self.assertIn("sysMemContainerCreate(&oskState.container", self.overlay)
        self.assertIn("oskLoadAsync(oskState.container", self.overlay)
        self.assertIn("sysMemContainerDestroy(oskState.container)", self.overlay)

    def test_async_lifecycle_covers_commit_cancel_and_unload(self) -> None:
        for status in (
            "SYSUTIL_OSK_LOADED",
            "SYSUTIL_OSK_DONE",
            "SYSUTIL_OSK_INPUT_CANCELED",
            "SYSUTIL_OSK_INPUT_ENTERED",
            "SYSUTIL_OSK_UNLOADED",
        ):
            self.assertIn(status, self.overlay)
        self.assertIn("oskUnloadAsync(&oskState.output)", self.overlay)
        self.assertIn("(void)oskAbort()", self.overlay)
        cancel = self.overlay.index("SYSUTIL_OSK_INPUT_CANCELED")
        unload = self.overlay.index("PSL1GHT_RequestOskUnload(SDL_FALSE)", cancel)
        self.assertLess(self.overlay.index("(void)oskAbort()", cancel), unload)
        self.assertIn("PSL1GHT_ReleaseOsk();", self.overlay)

    def test_unload_failure_retains_live_async_storage(self) -> None:
        begin = self.overlay.index("+PSL1GHT_RequestOskUnload(SDL_bool commit)")
        end = self.overlay.index("+int\n+PSL1GHT_BeginOsk", begin)
        body = self.overlay[begin:end]
        self.assertIn("WP610_OSK_UNLOAD_FAILED", body)
        self.assertIn("oskState.commit = SDL_FALSE;", body)
        self.assertIn("oskState.unloadRequested = SDL_FALSE;", body)
        self.assertNotIn("PSL1GHT_ReleaseOsk", body)
        self.assertNotIn("sysMemContainerDestroy", body)

    def test_utf16_output_is_surrogate_safe_and_uses_sdl_text_events(self) -> None:
        self.assertIn("codepoint >= 0xD800 && codepoint <= 0xDBFF", self.overlay)
        self.assertIn("low >= 0xDC00 && low <= 0xDFFF", self.overlay)
        self.assertIn("codepoint = 0xFFFD", self.overlay)
        self.assertIn("SDL_UCS4ToUTF8(codepoint, encoded)", self.overlay)
        self.assertIn("SDL_SendKeyboardText(text)", self.overlay)

    def test_builder_applies_hashes_and_verifies_wp610_overlay(self) -> None:
        self.assertIn('python3 "${root}/tools/verify_toolchain.py"', self.builder)
        self.assertIn('--root "${PS3DEV}"', self.builder)
        self.assertIn("wp610-xmb-osk-text-input.patch", self.builder)
        self.assertIn("apply_overlay 'WP-610 XMB OSK text input'", self.builder)
        self.assertIn('"${pad_hotplug_overlay}" "${osk_overlay}"', self.builder)
        self.assertIn("PSL1GHT_HasPhysicalKeyboard(_this)", self.builder)
        self.assertIn("oskLoadAsync(oskState.container", self.builder)
        self.assertIn("SDL_SendKeyboardText(text)", self.builder)
        self.assertIn("PSL1GHT_BeginOsk", self.builder)
        self.assertIn("does not import the PSL1GHT OSK service", self.builder)

    def test_report_preserves_the_physical_acceptance_boundary(self) -> None:
        boundary = self.evidence["evidence_boundary"]
        self.assertTrue(boundary["usb_keyboard_driver_retained"])
        self.assertTrue(boundary["usb_mouse_driver_retained"])
        self.assertTrue(boundary["screen_keyboard_callbacks_linked"])
        self.assertFalse(boundary["physical_console_confirmed"])
        self.assertFalse(boundary["xmb_osk_presented"])
        self.assertFalse(boundary["physical_keyboard_suppression_confirmed"])
        self.assertIn("Real-PS3 acceptance check", self.report)
        self.assertIn("normal startup does not focus a text field", self.readme)

    def test_report_records_the_passing_normal_runtime_path(self) -> None:
        runtime = self.evidence["runtime_evidence"]
        self.assertTrue(runtime["complete_game_shell_observed"])
        self.assertTrue(runtime["runtime_files_observed"])
        self.assertTrue(runtime["engine_running_observed"])
        self.assertEqual(runtime["fatal_lines"], 0)
        self.assertFalse(runtime["osk_requested_during_normal_startup"])


if __name__ == "__main__":
    unittest.main()
