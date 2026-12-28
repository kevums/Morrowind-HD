from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp785NativeWorldActiveGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (ROOT / "scripts/run-game-shell-rpcs3-wp705.ps1").read_text(
            encoding="utf-8-sig"
        )

    def test_bridge_reports_only_successful_uploaded_native_draws(self) -> None:
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1", self.bridge)
        self.assertIn("mLastExtraction.passed", self.bridge)
        self.assertIn("!mLastExtraction.aborted", self.bridge)
        self.assertIn("resources.drawsSubmitted != 0", self.bridge)
        self.assertIn("resources.geometryUploads != 0", self.bridge)
        self.assertIn(
            "/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt",
            self.bridge,
        )
        self.assertIn("writeNativeWorldActiveMarker", self.bridge)

    def test_marker_is_one_shot_per_backend_binding(self) -> None:
        self.assertIn("!mReportedActive", self.bridge)
        self.assertIn("mReportedActive = true;", self.bridge)
        self.assertGreaterEqual(self.bridge.count("mReportedActive = false;"), 2)

    def test_bridge_reports_install_callback_and_first_activity_boundary(self) -> None:
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_BRIDGE schema=1", self.bridge)
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_CALLBACK schema=1", self.bridge)
        self.assertIn("OPENMW_PS3_NATIVE_WORLD_OBSERVATION schema=1", self.bridge)
        self.assertIn("last_bridge=%u last_program=%u last_resource=%u", self.bridge)
        self.assertIn("program_sha=%.64s", self.bridge)
        catalog = (
            ROOT / "platform/ps3/shader_pack/ShaderPermutationCatalog.hpp"
        ).read_text(encoding="utf-8")
        self.assertIn("world_lit_reverse_z_off", catalog)
        self.assertIn(
            "cbb2c6f1be598104d0e226281e52c3c8455d8b39287d20eb53d8d5809988b761",
            catalog,
        )
        self.assertIn("world_lit_shadows_off_reverse_z_off", catalog)
        self.assertIn(
            "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2",
            catalog,
        )
        self.assertIn("mReportedObservation = true;", self.bridge)

    def test_runner_exposes_optional_native_world_gate(self) -> None:
        self.assertIn("[switch] $RequireNativeWorldActive", self.runner)
        self.assertIn("native_world_active_required", self.runner)
        self.assertIn("native_world_active_observed", self.runner)
        self.assertIn("[switch] $RequireNativeWorldMarkerFile", self.runner)
        self.assertIn("native_world_marker_file_observed", self.runner)
        self.assertIn("guest-native-world-active.txt", self.runner)
        self.assertIn("-or $nativeWorldActiveObserved", self.runner)

    def test_runner_can_select_a_real_video_renderer(self) -> None:
        self.assertIn("[switch] $UseVideoRenderer", self.runner)
        self.assertIn("if ($UseVideoRenderer) { '--no-gui' }", self.runner)
        self.assertIn("video_renderer_required", self.runner)

    def test_runner_can_gate_a_non_synthetic_content_file(self) -> None:
        self.assertIn("[string] $RequiredContentFile", self.runner)
        self.assertIn("required_content_file = $RequiredContentFile", self.runner)
        self.assertIn("required_content_loaded = $requiredContentLoaded", self.runner)
        self.assertIn("Loading content file {0}", self.runner)


if __name__ == "__main__":
    unittest.main()
