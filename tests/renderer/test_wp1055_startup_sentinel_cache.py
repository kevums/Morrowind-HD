from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
BACKEND = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"


class StartupSentinelCacheTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = BRIDGE.read_text(encoding="utf-8")
        cls.backend = BACKEND.read_text(encoding="utf-8")

    def test_immutable_draw_configuration_is_cached_once(self) -> None:
        self.assertIn("struct NativeWorldStartupSentinels", self.bridge)
        self.assertIn(
            "static const NativeWorldStartupSentinels Sentinels", self.bridge
        )
        self.assertIn("OPENMW_PS3_STARTUP_SENTINEL_CACHE", self.bridge)
        self.assertIn("immutable_paths=32 cached_flags=28 dynamic_paths=3", self.bridge)
        callback = self.bridge.split(
            "class NativeWorldDrawCallback final", 1
        )[1]
        self.assertNotIn(
            "fileExists(Tes3mpRemoteActorAbSentinelPath)", callback
        )
        self.assertNotIn(
            "fileExists(SinglePlayerWorldDiagnosticMaterialSentinelPath)",
            callback,
        )

    def test_live_requests_remain_dynamic_but_are_feature_gated(self) -> None:
        self.assertIn(
            "startup.tes3mpRemoteActorAb\n"
            "                    && fileExists(Tes3mpRemoteActorSuppressRequestPath)",
            self.bridge,
        )
        self.assertIn(
            "startup.singlePlayerWorldAb\n"
            "                        && fileExists(SinglePlayerWorldSuppressRequestPath)",
            self.bridge,
        )
        self.assertIn(
            "wp983PostDoorAllNegativeWControl)\n"
            "                    && fileExists(Wp983CameraToggleCompleteMarkerPath)",
            self.bridge,
        )

    def test_per_draw_fragment_sentinels_are_cached(self) -> None:
        for function_name in (
            "singlePlayerWorldDiagnosticAmbientFloorFragmentEnabled",
            "singlePlayerWorldDiagnosticHardcodedGreenFragmentEnabled",
            "singlePlayerWorldDiagnosticCpuPatchedAmbientFloorEnabled",
        ):
            body = self.backend.split(
                f"bool {function_name}() noexcept", 1
            )[1].split("\n        }", 1)[0]
            self.assertIn("static const bool Enabled", body)
            self.assertIn("return Enabled;", body)


if __name__ == "__main__":
    unittest.main()
