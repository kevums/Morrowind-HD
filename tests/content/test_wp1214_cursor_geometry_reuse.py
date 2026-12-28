import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SHA256 = "bb7fb4bc703692878c4f938c601cc1eaef7dd81c7de5b4d51da55d587f0fa5f1"
EBOOT_SHA256 = "0c3411abffeb0625b17639486623ab015c316189691fb900c0b3ab16d6b79c67"
PAYLOAD_MANIFEST_SHA256 = (
    "41392972ace4a0b2555f947448796eec3117468c4c47609184db7e22f989cb0f"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class CursorGeometryReuseContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sink_header = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.hpp"
        ).read_text(encoding="utf-8")
        cls.sink_source = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.world_bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.cursor_overlay = (
            ROOT / "overlays/openmw-0.51.0/wp1214-ps3-software-cursor.patch"
        ).read_text(encoding="utf-8")
        cls.timing_runner = (
            ROOT / "scripts/run-world-phase-timing-rpcs3-wp1211.ps1"
        ).read_text(encoding="utf-8")
        cls.host_test = (
            ROOT / "tests/renderer/test_osg_resource_lowering.cpp"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1214-software-cursor-geometry-reuse.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = json.loads(
            (
                ROOT
                / "reports/runtime/wp1214-software-cursor-rpcs3-0001/result.json"
            ).read_text(encoding="utf-8-sig")
        )
        cls.stage_root = ROOT / (
            "artifacts/diagnostics/"
            "wp1214-software-cursor-hardware-save-safe"
        )
        cls.stage = cls.stage_root / "stage"

    def test_ps3_uses_mygui_cursor_instead_of_missing_sdl_cursor_plane(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.cursor_overlay)
        self.assertIn("mCursorManager->setEnabled(false)", self.cursor_overlay)
        self.assertIn(
            "MyGUI::PointerManager::getInstance().setVisible(",
            self.cursor_overlay,
        )
        self.assertIn("mCursorVisible && mCursorActive", self.cursor_overlay)
        self.assertIn("OPENMW_PS3_SOFTWARE_CURSOR schema=1", self.cursor_overlay)

    def test_software_cursor_follows_both_visibility_lifecycle_setters(self) -> None:
        visible = self.cursor_overlay.split(
            "void WindowManager::setCursorVisible", 1
        )[1].split("void WindowManager::setCursorActive", 1)[0]
        active = self.cursor_overlay.split(
            "void WindowManager::setCursorActive", 1
        )[1].split("void WindowManager::onRetrieveTag", 1)[0]
        for body in (visible, active):
            self.assertIn("#if defined(__PSL1GHT__)", body)
            self.assertIn("mCursorVisible && mCursorActive", body)

    def test_resident_geometry_hit_precedes_full_description(self) -> None:
        emit = self.sink_source.split(
            "bool OsgNativeResourceSink::emit", 1
        )[1].split("void OsgNativeResourceSink::reject", 1)[0]
        self.assertLess(
            emit.index("reuseGeometry(draw, geometryPlan, geometry)"),
            emit.index("describeGeometry(draw, geometryPlan)"),
        )
        self.assertIn("if (!reusedGeometry)", emit)
        self.assertIn("else if (!reusedGeometry", emit)

    def test_fast_geometry_path_is_constant_time_and_strongly_validated(self) -> None:
        fast = self.sink_source.split(
            "bool OsgNativeResourceSink::reuseGeometry", 1
        )[1].split("bool OsgNativeResourceSink::ensureGeometry", 1)[0]
        self.assertNotIn("for (", fast)
        for key in (
            "entry.geometry.get() != draw.geometry",
            "entry.primitives.get() != draw.primitives",
            "entry.positions.get() != draw.positions",
            "entry.normals.get() != draw.normals",
            "entry.texCoords.get() != draw.texCoords",
            "entry.colors.get() != draw.colors",
            "entry.modifiedCounts != modifiedCounts",
            "draw.positions->size() > (1U << 16U)",
            "draw.primitives->getMode() != osg::PrimitiveSet::TRIANGLES",
            "dynamic_cast<const osg::DrawElementsUShort*>",
            "dynamic_cast<const osg::DrawArrays*>",
        ):
            self.assertIn(key, fast)
        self.assertIn("geometryDescriptionBypasses", fast)

    def test_geometry_bypass_is_observable_and_runner_is_back_compatible(self) -> None:
        self.assertIn("geometryDescriptionBypasses", self.sink_header)
        self.assertIn("geometry_describe_bypasses=%u", self.world_bridge)
        self.assertIn(
            "(?:geometry_describe_bypasses=(?<geometryDescribeBypasses>[0-9]+) )?",
            self.timing_runner,
        )
        self.assertIn("geometry_describe_bypasses", self.timing_runner)
        self.assertIn("geometryDescriptionBypasses == 1", self.host_test)

    def test_rpcs3_exercises_every_resident_hit_bypass_without_regression(self) -> None:
        self.assertTrue(self.runtime["passed"])
        self.assertTrue(self.runtime["geometry_description_bypass_gate_passed"])
        self.assertEqual(self.runtime["geometry_front_lookups"], 187)
        self.assertEqual(self.runtime["geometry_front_hits"], 181)
        self.assertEqual(self.runtime["geometry_describe_bypasses"], 181)
        self.assertEqual(self.runtime["left_geometry_describe_bypasses"], 91)
        self.assertEqual(self.runtime["right_geometry_describe_bypasses"], 90)
        self.assertEqual(self.runtime["software_cursor_enable_markers"], 1)
        self.assertEqual(self.runtime["paged_object_instances_observed"], 108)
        self.assertEqual(self.runtime["stereo_ui_submission_reduction_fraction"], 0.5)
        self.assertGreaterEqual(self.runtime["minimum_available_bytes"], 12582912)
        self.assertEqual(self.runtime["fatal_lines"], 0)
        self.assertEqual(self.runtime["cell_enomem_lines"], 0)

    def test_verified_hardware_package_is_save_safe_and_content_free(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, 26513984)
        self.assertEqual(sha256_file(package_path), PACKAGE_SHA256)
        self.assertEqual(package["version"], "02.25")
        self.assertEqual(package["files"], 406)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 469)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertEqual(sha256_file(self.stage / "USRDIR/EBOOT.BIN"), EBOOT_SHA256)
        self.assertEqual(
            sha256_file(self.stage_root / "PAYLOAD-SHA256SUMS"),
            PAYLOAD_MANIFEST_SHA256,
        )
        self.assertEqual(list(self.stage.rglob("*.omwsave")), [])
        self.assertTrue(
            (self.stage / "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled").is_file()
        )
        self.assertFalse(
            (self.stage / "USRDIR/openmw/wp1211-world-phase-timing.enabled").exists()
        )
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in self.stage.rglob("*")
                if path.is_file()
            )
        )

    def test_report_keeps_physical_performance_claim_pending(self) -> None:
        boundary = self.report["performance_claim_boundary"]
        self.assertFalse(boundary["hardware_frame_rate_improvement_claimed"])
        self.assertFalse(boundary["hardware_loading_time_improvement_claimed"])
        self.assertEqual(
            boundary["deterministic_claim"],
            "all 181 sampled validated resident geometry hits bypassed repeated "
            "O(index-count) geometry description work",
        )
        self.assertIn("pending", self.report["physical_acceptance"]["status"])


if __name__ == "__main__":
    unittest.main()
