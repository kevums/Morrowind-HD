import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "ac246c5097d421e805a42799a4be2e6fd07df96539b43f129a2fb586bf72d8b7"
PACKAGE_SHA256 = "c544cb00ee9590886dddc46c67c45629fd5b7d74bc9a8054a6d3ea9846decb18"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class FramePackedStereoRenderingContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.backend = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.eye_overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1205-ps3-stereo-eye-route.patch"
        ).read_text(encoding="utf-8")
        cls.separation_overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1205-ps3-stereo-eye-separation.patch"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1205-frame-packed-stereo-rendering.json")
            .read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1205-1080p-sbs-stereo-rpcs3-0013/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.image = json.loads(
            (
                ROOT
                / "reports/runtime/wp1205-1080p-sbs-stereo-rpcs3-0013/1080p-sbs-stereo-image-analysis.json"
            ).read_text(encoding="utf-8")
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1205-frame-packed-stereo-rendering-hardware-save-safe"
        )

    def test_eye_identity_and_separation_are_wired_into_openmw(self) -> None:
        self.assertIn("openmwPs3StereoEye", self.eye_overlay)
        self.assertIn("openmwPs3StereoEye", self.bridge)
        self.assertIn("0.5 * ds->getEyeSeparation()", self.separation_overlay)
        self.assertIn("routeTaggedStereoViewport", self.bridge)

    def test_ui_program_bind_invalidates_world_pipeline_cache(self) -> None:
        ui_bind = self.backend.index("rsxLoadVertexProgram(mContext, mUiVertexProgram")
        invalidation = self.backend.index("mHaveConstantState = false;", ui_bind)
        fragment_invalidation = self.backend.index(
            "mBoundWorldFragmentVariant = MaxWorldFragmentVariants;", ui_bind
        )
        self.assertLess(invalidation, fragment_invalidation)

    def test_rpcs3_proves_two_non_blank_distinct_eye_images(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["side_by_side_1080p_gate_passed"])
        self.assertTrue(self.runtime["side_by_side_1080p_balanced_eye_draws_observed"])
        self.assertEqual(self.runtime["side_by_side_1080p_left_world_draws"], 6)
        self.assertEqual(self.runtime["side_by_side_1080p_right_world_draws"], 6)
        self.assertTrue(self.runtime["side_by_side_1080p_stereo_image_gate_passed"])
        self.assertTrue(self.image["left_eye_image_passed"])
        self.assertTrue(self.image["right_eye_image_passed"])
        self.assertTrue(self.image["stereo_disparity_passed"])
        self.assertGreater(self.image["eye_difference_fraction"], 0.95)
        self.assertEqual(self.runtime["total_object_instances_accepted"], 108)
        self.assertGreater(self.runtime["minimum_available_bytes"], 0)
        self.assertEqual(self.runtime["fatal_lines"], 0)

    def test_save_safe_frame_packed_stage_retains_hardware_request(self) -> None:
        stage = self.stage_root / "stage"
        self.assertEqual(
            sha256_file(stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256
        )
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

    def test_package_is_verified_and_physical_frame_packed_is_pending(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.18")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        verification = json.loads(
            (
                package_path.parent / "PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 406)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 469)
        self.assertEqual(self.report["physical_acceptance"]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
