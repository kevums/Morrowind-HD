from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGER = ROOT / "scripts/stage-cloud-gradient-composite-rpcs3-wp1180.ps1"
RUNNER = ROOT / "scripts/run-cloud-gradient-composite-rpcs3-wp1180.ps1"
PACKAGER = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1180.sh"


class Wp1180CloudGradientCompositeContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
        ).read_text(encoding="utf-8")
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.packager = PACKAGER.read_text(encoding="utf-8")

    def test_candidate_is_release_disabled_and_cloud_only(self) -> None:
        self.assertIn("Wp1180CloudGradientCompositeSentinelPath", self.backend)
        self.assertIn("wp1180-cloud-gradient-composite.enabled", self.backend)
        self.assertIn(
            "wp1180GradientCompositeEnabled && packet.skyPass == 2",
            self.backend,
        )
        self.assertIn("release_default=0 sky_pass=2", self.backend)

    def test_candidate_reconstructs_the_wp1141_gradient_per_fragment(self) -> None:
        self.assertIn(
            "float gradientBackgroundComposite = saturate(skyParameters.x - 2.0);",
            self.shader,
        )
        self.assertIn("float3 gradientAtmosphereBackground = lerp(", self.shader)
        self.assertIn(
            "fogColor.xyz, atmosphereBackground, passColor.a);",
            self.shader,
        )

    def test_desktop_cloud_equation_uses_an_independent_alpha_scalar(self) -> None:
        self.assertIn(
            "float cloudAlpha = sampled.a * passColor.a * opacity;",
            self.shader,
        )
        self.assertIn(
            "gradientAtmosphereBackground, cloudSourceRgb, cloudAlpha);",
            self.shader,
        )
        self.assertIn("source_rgb=desktop_cloud_formula", self.backend)
        self.assertIn(
            "source_alpha=texture_times_vertex_times_opacity", self.backend
        )

    def test_candidate_preserves_depth_and_disables_x8_hardware_blend(self) -> None:
        self.assertIn(
            "if (wp1138ManualComposite || wp1180GradientComposite",
            self.backend,
        )
        self.assertIn("hardware_blend=disabled", self.backend)
        self.assertIn("world_depth_occlusion=preserved", self.backend)

    def test_nativepack_pins_the_new_raw_image_and_single_player_boundary(self) -> None:
        self.assertIn(
            "f8fa3b4805a8dbb2ec7d23581d9a088719e0f52853ee52cfc35886817345a900",
            self.packager,
        )
        self.assertIn("OPENMW_PS3_WP1180_CLOUD_GRADIENT_COMPOSITE", self.packager)
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("verify_ps3_inline_savres.py", self.packager)
        self.assertIn("verify_ps3_linked_elf_import_table.py", self.packager)

    def test_control_and_candidate_use_one_exact_cell_image(self) -> None:
        exact_eboot = (
            "05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33"
        )
        for source in (self.stager, self.runner):
            self.assertIn(exact_eboot, source)
            self.assertIn("control", source)
            self.assertIn("candidate", source)
            self.assertIn("physical_ps3_evidence", source)
            self.assertIn("hardware_test_requested", source)
        self.assertIn("comparison_only_sentinel_delta = $true", self.stager)
        self.assertIn("release_default = $false", self.stager)

    def test_comparison_keeps_the_authentic_wp1179_route(self) -> None:
        for sentinel in (
            "wp961-door-activation.enabled",
            "wp1054-canonical-name-commit.enabled",
            "wp1055-canonical-race-traversal.enabled",
            "wp1059-canonical-race-selection.enabled",
            "wp1061-canonical-class-choice.enabled",
            "wp1090-populated-exterior.enabled",
            "wp1092-seyda-neen-panorama.enabled",
        ):
            self.assertIn(sentinel, self.stager)
        self.assertIn("wp1180-vgamepad-new-game-feedback.py", self.runner)
        self.assertIn("WP1180_VGAMEPAD_AUTOSTART_READY", self.runner)
        self.assertIn("helperReadyDeadline", self.runner)
        self.assertIn("PpuDecoder = 'Recompiler (LLVM)'", self.runner)
        self.assertIn("'-PpuDecoder', $PpuDecoder", self.runner)
        self.assertIn("phase=click name=newgame", self.runner)
        self.assertIn("maxResidents -ge 92", self.runner)
        self.assertIn("direct_position_write=0 direct_teleport=0 console=0", self.runner)

        helper = (
            ROOT / "scripts/wp1180-vgamepad-new-game-feedback.py"
        ).read_text(encoding="utf-8")
        self.assertIn("FOCUS_NEW_GAME", helper)
        self.assertIn("CLICK_NEW_GAME", helper)
        self.assertIn("WP1180_VGAMEPAD_FOCUS_ACK", helper)
        self.assertIn("feedback=guest_tty", helper)

    def test_candidate_marker_is_required_only_for_candidate(self) -> None:
        self.assertIn("wp1180-cloud-gradient-composite.enabled", self.stager)
        self.assertIn("wp1180-cloud-gradient-composite.enabled", self.runner)
        self.assertIn("candidateMarker -eq ($Variant -eq 'candidate')", self.runner)
        self.assertIn("wp1180_variant_marker_correct", self.runner)


if __name__ == "__main__":
    unittest.main()
