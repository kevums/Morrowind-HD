from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp1054-diagnostic-osk-name-commit.patch"
)
BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"


class DiagnosticOskNameCommitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.builder = BUILDER.read_text(encoding="utf-8")

    def test_bypass_requires_a_fixed_diagnostic_sentinel(self) -> None:
        self.assertIn("/app_home/openmw/", self.overlay)
        self.assertIn("wp1054-canonical-name-commit.enabled", self.overlay)
        self.assertIn('fopen(', self.overlay)
        self.assertIn('"rb"', self.overlay)

    def test_normal_nonempty_osk_commit_has_precedence(self) -> None:
        normal = self.overlay.index("normalCommit = SDL_TRUE")
        fallback = self.overlay.index(
            "!normalCommit && PSL1GHT_WP1054DiagnosticNameCommitEnabled()"
        )
        self.assertLess(normal, fallback)
        self.assertIn("oskState.output.res == OSK_OK", self.overlay)
        self.assertIn("PSL1GHT_OskTextToUtf8", self.overlay)

    def test_fallback_queues_text_before_return(self) -> None:
        text = self.overlay.index("SDL_SendKeyboardText(diagnosticName)")
        pressed = self.overlay.index(
            "SDL_SendKeyboardKey(SDL_PRESSED, SDL_SCANCODE_RETURN)"
        )
        released = self.overlay.index(
            "SDL_SendKeyboardKey(SDL_RELEASED, SDL_SCANCODE_RETURN)"
        )
        self.assertLess(text, pressed)
        self.assertLess(pressed, released)
        self.assertIn('static const char diagnosticName[] = "Nerevar"', self.overlay)

    def test_runtime_marker_identifies_diagnostic_origin(self) -> None:
        self.assertIn("OPENMW_PS3_WP1054_OSK_AUTOCOMMIT schema=1", self.overlay)
        self.assertIn("source=diagnostic_sentinel", self.overlay)

    def test_builder_applies_and_verifies_overlay(self) -> None:
        self.assertIn("wp1054-diagnostic-osk-name-commit.patch", self.builder)
        self.assertIn("apply_overlay 'WP-1054 diagnostic OSK name commit'", self.builder)
        self.assertIn("OPENMW_PS3_WP1054_OSK_AUTOCOMMIT schema=1", self.builder)


if __name__ == "__main__":
    unittest.main()
