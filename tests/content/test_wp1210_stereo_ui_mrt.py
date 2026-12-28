import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "855dba857bb1aea8514fc38a8a29e874303acca384ccf3021d79a0e395481e75"
EBOOT_SHA256 = "ac6bfcc99c934307c62b33ac2ad78dfab1566493ebc18fe5c6ce733999f06271"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class StereoUiMrtContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.shader = (
            ROOT / "platform/ps3/shader_pack/sources/ui_textured_stereo_mrt.fcg"
        ).read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.header = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.fixed_ui_runner = (
            ROOT / "scripts/run-ps3-stereo-fixed-ui-rpcs3-wp1206.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1210-stereo-ui-mrt.json").read_text(
                encoding="utf-8"
            )
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1210-stereo-ui-mrt-rpcs3-0002/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage = (
            ROOT / "artifacts/diagnostics/wp1210-stereo-ui-mrt-hardware-save-safe/stage"
        )

    def test_shader_writes_the_same_ui_color_to_both_mrt_outputs(self) -> None:
        self.assertIn("out float4 leftColor : COLOR0", self.shader)
        self.assertIn("out float4 rightColor : COLOR1", self.shader)
        self.assertIn("leftColor = color;", self.shader)
        self.assertIn("rightColor = color;", self.shader)
        self.assertIn("ui_textured_stereo_mrt.fcg", self.cmake)

    def test_backend_limits_mrt_to_an_exact_fixed_ui_eye_pair(self) -> None:
        for token in (
            "kind == Renderer::StereoDrawKind::FixedUi",
            "plan.routeCount == 2",
            "NativeDrawTarget::LeftEye",
            "NativeDrawTarget::RightEye",
            "plan.routes[0].viewport == plan.routes[1].viewport",
            "plan.routes[0].scissor == plan.routes[1].scissor",
            "GCM_SURFACE_TARGET_MRT1",
            "rsxSetBlendEnableMrt",
            "submitUi(routed, true)",
        ):
            self.assertIn(token, self.backend)
        self.assertIn("stereoUiMrtDraws", self.header)
        self.assertIn("stereoUiDrawsSaved", self.header)

    def test_inherited_fixed_ui_parser_accepts_new_optional_counters(self) -> None:
        self.assertIn("(?:stereo_ui_mrt_draws=", self.fixed_ui_runner)
        self.assertIn("stereo_ui_draws_saved=", self.fixed_ui_runner)

    def test_rpcs3_halves_submissions_without_regressing_renderer(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["stereo_ui_mrt_gate_passed"])
        self.assertEqual(self.runtime["stereo_ui_logical_left_draws"], 2597)
        self.assertEqual(self.runtime["stereo_ui_logical_right_draws"], 2597)
        self.assertEqual(self.runtime["stereo_ui_mrt_physical_draws"], 2597)
        self.assertEqual(self.runtime["stereo_ui_draws_saved"], 2597)
        self.assertEqual(self.runtime["stereo_ui_submission_reduction_fraction"], 0.5)
        self.assertEqual(self.runtime["side_by_side_1080p_left_world_draws"], 6)
        self.assertEqual(self.runtime["side_by_side_1080p_right_world_draws"], 6)
        self.assertGreaterEqual(
            self.runtime["stereo_fixed_ui_overlap_fraction"], 0.99
        )
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_verified_package_is_save_safe_and_content_free(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26509376)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.23")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertEqual(
            sha256_file(self.stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256
        )
        self.assertEqual(list(self.stage.rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in self.stage.rglob("*")
                if path.is_file()
            )
        )

    def test_report_does_not_overclaim_physical_performance(self) -> None:
        boundary = self.report["performance_claim_boundary"]
        self.assertFalse(boundary["hardware_frame_rate_improvement_claimed"])
        self.assertFalse(boundary["hardware_loading_time_improvement_claimed"])
        self.assertIn("pending", self.report["physical_acceptance"]["status"])


if __name__ == "__main__":
    unittest.main()
