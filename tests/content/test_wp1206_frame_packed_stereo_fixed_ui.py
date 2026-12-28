import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "a13b9ff9f3d458cb26198c46a3dcc3de172910f783913469a7071393b8daef13"
PACKAGE_SHA256 = "9dcfd0cd8052de42761d2c7601471dcfc4e1c96bb03fe6b6dbeae14c6104efbc"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class FramePackedStereoFixedUiContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.backend_header = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.ui_header = (
            ROOT / "platform/ps3/osg/OsgMyGuiBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1206-frame-packed-stereo-fixed-ui.json")
            .read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (ROOT / "reports/runtime/wp1206-stereo-fixed-ui-rpcs3-0004/result.json")
            .read_text(encoding="utf-8-sig")
        )
        cls.image = json.loads(
            (
                ROOT
                / "reports/runtime/wp1206-stereo-fixed-ui-rpcs3-0004/stereo-fixed-ui-image-analysis.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1206-frame-packed-stereo-fixed-ui-hardware-save-safe"
        )

    def test_ui_is_deferred_until_before_frame_retirement(self) -> None:
        defer = self.backend.index("return deferStereoUi(packet);")
        flush = self.backend.index("flushDeferredStereoUi();")
        clear = self.backend.index("clearFrameTextures();", flush)
        fence = self.backend.index("rsxSetWriteBackendLabel", flush)
        self.assertGreater(defer, 0)
        self.assertLess(flush, clear)
        self.assertLess(flush, fence)
        self.assertIn("MaxDeferredStereoUiPackets = 256", self.backend_header)

    def test_complete_live_ui_traversal_remains_resident(self) -> None:
        self.assertIn("MaxGeometryResidents = 128", self.ui_header)
        self.assertIn("MaxGeometryResources = 577", self.backend_header)
        self.assertIn("ReservedUiGeometryResources = 129", self.backend_header)
        self.assertIn("MaxGeometryResources - ReservedUiGeometryResources", self.backend_header)

    def test_rpcs3_proves_lossless_matching_ui_in_both_eyes(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["stereo_fixed_ui_gate_passed"])
        self.assertEqual(self.runtime["stereo_fixed_ui_deferred_packets"], 2702)
        self.assertEqual(self.runtime["stereo_fixed_ui_flushed_packets"], 2702)
        self.assertEqual(self.runtime["stereo_fixed_ui_queue_overflows"], 0)
        self.assertEqual(self.runtime["stereo_fixed_ui_left_draws"], 2702)
        self.assertEqual(self.runtime["stereo_fixed_ui_right_draws"], 2702)
        self.assertTrue(self.image["fixed_ui_correspondence_passed"])
        self.assertGreater(self.image["fixed_ui_overlap_fraction"], 0.999)
        self.assertTrue(self.image["stereo_disparity_passed"])
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_save_safe_stage_retains_frame_packed_request(self) -> None:
        stage = self.stage_root / "stage"
        self.assertEqual(sha256_file(stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256)
        self.assertTrue(
            (stage / "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
            .is_file()
        )
        self.assertFalse(
            (stage / "USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
            .exists()
        )
        self.assertEqual(list(stage.rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in stage.rglob("*")
                if path.is_file()
            )
        )

    def test_package_is_verified_and_physical_result_is_recorded(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.19")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        verification = json.loads(
            (package_path.parent / "PACKAGE-VERIFICATION.json")
            .read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 406)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 469)
        physical = self.report["physical_acceptance"]
        self.assertEqual(
            physical["status"], "functional_pass_performance_failed"
        )
        self.assertTrue(physical["frame_packed_mode_entered"])
        self.assertTrue(physical["fixed_ui_correct"])
        self.assertTrue(physical["default_depth_acceptable"])
        self.assertFalse(
            physical["land_and_distant_object_streaming_acceptable"]
        )
        self.assertFalse(physical["overall_frame_rate_acceptable"])
        self.assertFalse(physical["numeric_frame_rate_measured"])


if __name__ == "__main__":
    unittest.main()
