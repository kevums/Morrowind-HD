from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp800NativeWorldFrameReadbackRunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = (
            ROOT / "scripts/run-native-world-frame-readback-rpcs3-wp800.ps1"
        ).read_text(encoding="utf-8")

    def test_runner_composes_the_certified_wp795_gate(self) -> None:
        self.assertIn(
            "run-native-world-presentation-rpcs3-wp795.ps1",
            self.runner,
        )
        self.assertIn("[bool]$result.wp795_gate_passed", self.runner)
        self.assertIn("$result.work_package = 'WP-800'", self.runner)

    def test_runner_enables_and_restores_real_rsx_rasterization(self) -> None:
        self.assertIn("'config\\config.yml'", self.runner)
        self.assertIn("Renderer:[ \\t]*).+$'", self.runner)
        self.assertIn("'${1}\"Vulkan\"'", self.runner)
        self.assertIn("$arguments += '-UseVideoRenderer'", self.runner)
        self.assertIn("Write Color Buffers", self.runner)
        self.assertIn("'${1}true'", self.runner)
        self.assertIn("Disable On-Disk Shader Cache", self.runner)
        self.assertIn("rpcs3_disk_shader_cache_disabled = $true", self.runner)
        self.assertIn("$originalConfig = [IO.File]::ReadAllBytes", self.runner)
        self.assertIn("[IO.File]::WriteAllBytes($rpcs3Config, $originalConfig)", self.runner)

    def test_runner_forwards_the_required_content_file(self) -> None:
        self.assertIn("[string] $RequiredContentFile", self.runner)
        self.assertIn("'-RequiredContentFile', $RequiredContentFile", self.runner)

    def test_runner_forwards_the_session_mode(self) -> None:
        self.assertIn("[ValidateSet('Tes3mp', 'SinglePlayer')]", self.runner)
        self.assertIn("'-ExpectedSessionMode', $ExpectedSessionMode", self.runner)

    def test_runner_clears_and_captures_only_wp800_artifacts(self) -> None:
        for guest_name in (
            "openmw_ps3_wp800_native_world_readback.txt",
            "openmw_ps3_wp800_native_world_frame.ppm",
            "openmw_ps3_wp800_native_world_draw.txt",
        ):
            self.assertIn(guest_name, self.runner)
        self.assertIn("Remove-Item -LiteralPath $guestReadbackMarker", self.runner)
        self.assertIn("Remove-Item -LiteralPath $guestReadbackImage", self.runner)
        self.assertIn("guest-native-world-readback.txt", self.runner)
        self.assertIn("guest-native-world-frame.ppm", self.runner)
        self.assertIn("guest-native-world-draw.txt", self.runner)

    def test_runner_requires_marker_dimensions_and_nonuniformity(self) -> None:
        for token in (
            "$status -eq 'captured'",
            "$width -eq 1280",
            "$height -eq 720",
            "$different -gt 0",
            "$nonBlack -gt 0",
            "$maximumLuma -gt $minimumLuma",
            "$worldRegionHeight -eq 540",
            "$worldRegionNonBlack -gt 0",
            "$worldRegionMaximumLuma -gt $worldRegionMinimumLuma",
            "$alternateBuffer -ge 0",
            "$alternateDifferent -gt 0",
            "$depthDifferent -gt 0",
            "$imageWritten",
            "$markerPassed",
        ):
            self.assertIn(token, self.runner)

    def test_runner_validates_the_ppm_container_and_promotes_result(self) -> None:
        self.assertIn("'^P6\\n(\\d+) (\\d+)\\n255\\n'", self.runner)
        self.assertIn("$ppmHeaderBytes + $pixels * 3", self.runner)
        self.assertIn("native_world_readback_image_sha256", self.runner)
        self.assertIn("native_world_readback_ppm_valid", self.runner)
        self.assertIn("verify_native_world_frame_readback.py", self.runner)
        self.assertIn("native_world_readback_independent_passed", self.runner)
        self.assertIn("$independentDifferent -le $different", self.runner)
        self.assertIn(
            "native_world_readback_independent_rgb_different_bounded_by_rgba",
            self.runner,
        )
        self.assertIn("$independentMatchesMarker", self.runner)
        self.assertIn("native_world_readback_alternate_buffer", self.runner)
        self.assertIn("native_world_readback_alternate_different_pixels", self.runner)
        self.assertIn("native_world_readback_shadow_different_pixels", self.runner)
        self.assertIn("native_world_readback_depth_different_pixels", self.runner)
        self.assertIn("depth_different={9}", self.runner)
        self.assertIn("$verifierExitCode -eq 0", self.runner)
        self.assertIn("wp800_gate_passed", self.runner)
        self.assertIn("$result.passed = $gatePassed", self.runner)


if __name__ == "__main__":
    unittest.main()
