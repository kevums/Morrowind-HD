import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "c8975089071d14ae95c2a227957872830bc55d6d25058ef4cba8cd1553d9c67a"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class FramePackedHardwareRequestContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pregame = (
            ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.display = (
            ROOT / "platform/ps3/renderer/DisplayProfilePolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.layout = (
            ROOT / "platform/ps3/renderer/StereoLayoutPolicy.hpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-frame-packed-hardware-request-rpcs3-wp1204.ps1"
        ).read_text(encoding="utf-8")
        cls.water_runner = (
            ROOT / "scripts/run-ps3-profile-scaled-water-drift-rpcs3-wp1203.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1204-frame-packed-hardware-request.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1204-frame-packed-request-fallback-rpcs3-0001/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1204-frame-packed-hardware-request-hardware-save-safe"
        )

    def test_true_frame_packed_layout_and_depth_contract_remain_active(self) -> None:
        for source in (
            "FramePacked720p30",
            "1280, 1470, 1280, 720, 2, 30",
            "StereoDepthMinimumStep = 0",
            "StereoDepthDefaultStep = 10",
            "StereoDepthMaximumStep = 20",
        ):
            self.assertIn(source, self.display)
        for source in (
            "StereoEye::Left, 0, 0, 1280, 720, 0",
            "StereoEye::Right, 0, 750, 1280, 720, 0",
            "layout.blankingY == 720",
            "layout.blankingHeight == 30",
        ):
            self.assertIn(source, self.layout)

    def test_hardware_request_is_explicit_and_unavailable_path_is_safe(self) -> None:
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", self.pregame)
        self.assertIn("OPENMW_PS3_WP1204_FRAME_PACKED_REQUEST", self.pregame)
        self.assertIn("FramePacked720p30", self.pregame)
        self.assertIn("videoGetResolutionAvailability", self.rsx)
        self.assertIn("OPENMW_PS3_WP1204_FRAME_PACKED_AVAILABILITY", self.rsx)
        self.assertIn("requestedProfile = Renderer::DisplayProfile::Hd720p60", self.rsx)
        self.assertIn("effective_profile=2 effective_size=1280x1470", self.rsx)
        self.assertIn("effective_profile=0 effective_size=1280x720", self.rsx)

    def test_rpcs3_proves_request_and_safe_fallback_without_regressions(self) -> None:
        result = self.runtime
        self.assertTrue(result["passed"])
        self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
        self.assertTrue(result["frame_packed_request_observed"])
        self.assertTrue(result["frame_packed_saved_selection_observed"])
        self.assertTrue(result["frame_packed_handoff_selection_observed"])
        self.assertEqual(result["frame_packed_availability_code"], 0)
        self.assertTrue(result["frame_packed_rpcs3_unavailable_observed"])
        self.assertTrue(result["frame_packed_safe_mono_fallback_observed"])
        self.assertTrue(result["frame_packed_mono_transition_observed"])
        self.assertTrue(result["profile_scaled_water_drift_gate_passed"])
        self.assertTrue(result["ps3_controller_ui_observed"])
        self.assertTrue(result["distant_terrain_enabled"])
        self.assertEqual(result["total_object_instances_accepted"], 108)
        self.assertEqual(result["minimum_available_bytes"], 19_636_224)
        self.assertEqual(result["fatal_lines"], 0)

    def test_runner_reuse_keeps_wp1203_defaults(self) -> None:
        for source in (
            "ExpectedEbootSha256",
            "ExpectedStageWorkPackage",
            "RunnerWorkPackage",
            "ResultWorkPackagePrefix",
        ):
            self.assertIn(source, self.water_runner)
        self.assertIn("'WP-1203-PROFILE-SCALED-WATER-DRIFT-CANDIDATE'", self.water_runner)
        self.assertIn("'WP-1204'", self.runner)

    def test_package_is_verified_owner_safe_and_requests_physical_confirmation(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.17")
        self.assertEqual(package["files"], 406)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 469)
        self.assertTrue(package["verified"])
        self.assertEqual(self.report["physical_acceptance"]["status"], "pending")
        stage_result = json.loads((self.stage_root / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(stage_result["frame_packed_hardware_request"])
        self.assertEqual(stage_result["automatic_display_profile"], "720p_frame_packed_30")
        self.assertFalse(stage_result["physical_frame_packed_evidence"])
        self.assertEqual(list((self.stage_root / "stage").rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in (self.stage_root / "stage").rglob("*")
                if path.is_file()
            )
        )
        verification = json.loads(
            (
                ROOT
                / "artifacts/updates/wp1204-v2.17-frame-packed-hardware-request-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 406)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 469)


if __name__ == "__main__":
    unittest.main()
