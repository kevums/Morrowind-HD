from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp898RemoteActorAbContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx_header = (ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp").read_text(
            encoding="utf-8"
        )
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.bridge = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.stage_tool = (
            ROOT / "tools/stage_owned_goty_remote_actor_ab_rpcs3_wp898.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-remote-actor-ab-rpcs3-wp898.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.verifier = (
            ROOT / "tools/verify_remote_actor_ab_frames_wp898.py"
        ).read_text(encoding="utf-8")

    def test_ab_capture_is_opt_in_and_reuses_tiled_readback(self) -> None:
        self.assertIn("/app_home/openmw/wp898-remote-actor-ab.enabled", self.rsx)
        self.assertIn("captureNativeWorldFrameTo", self.rsx)
        self.assertIn("mTes3mpRemoteActorAbRequested", self.rsx_header)
        self.assertIn("releaseReadback()", self.rsx)

    def test_present_capture_precedes_single_actor_suppression(self) -> None:
        updated = self.rsx.index("Tes3mpRemoteActorUpdatedRenderMarkerPath")
        present = self.rsx.index("Tes3mpRemoteActorPresentImagePath", updated)
        request = self.rsx.index("Tes3mpRemoteActorSuppressRequestPath", present)
        absent = self.rsx.index("Tes3mpRemoteActorAbsentImagePath", request)
        self.assertLess(updated, present)
        self.assertLess(present, request)
        self.assertLess(request, absent)

    def test_only_updated_remote_actor_draws_are_suppressed(self) -> None:
        suppression = self.world.index("mSuppressTes3mpRemoteActor")
        updated = self.world.index("draw.tes3mpRemoteActorUpdated", suppression)
        handled = self.world.index("return true", updated)
        downstream = self.world.index("mResourceSink.emit", handled)
        self.assertLess(suppression, updated)
        self.assertLess(updated, handled)
        self.assertLess(handled, downstream)

    def test_projection_control_allows_animated_actor_model_view(self) -> None:
        self.assertIn("resolvedDrawProjectionHash", self.bridge)
        self.assertIn("resolvedDrawMatrixHash", self.bridge)
        self.assertIn("tes3mpRemoteActorUpdatedFirstProjectionHash", self.sink)
        self.assertIn("first_projection_hash", self.world)
        self.assertIn("first_matrix_hash", self.world)
        self.assertIn("remote_actor_ab_projection_stable", self.runner)
        self.assertIn("remote_actor_ab_full_matrix_stable", self.runner)

    def test_opt_in_actor_highlight_is_solid_and_audited(self) -> None:
        self.assertIn("tes3mpRemoteActorDiagnosticHighlight", self.world)
        self.assertIn("ensureDiagnosticTexture", self.sink)
        self.assertIn("0xffffffffU", self.sink)
        self.assertIn("packet.depthTest = false", self.sink)
        self.assertIn("packet.depthWrite = false", self.sink)
        self.assertIn("diagnostic_texture_uploads", self.world)
        self.assertIn("remote_actor_ab_diagnostic_highlight_passed", self.runner)

    def test_runner_and_stage_keep_emulator_and_owner_boundaries(self) -> None:
        self.assertIn("run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1", self.runner)
        self.assertIn("verify_remote_actor_ab_frames_wp898.py", self.runner)
        self.assertIn("wp898_gate_passed", self.runner)
        self.assertIn("bounded_difference", self.verifier)
        self.assertIn("spatially_localized", self.verifier)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage_tool)
        self.assertIn('"owner_source_paths_included": False', self.stage_tool)
        self.assertIn('"physical_hardware_target": False', self.stage_tool)
        self.assertIn('"distributable": False', self.stage_tool)


if __name__ == "__main__":
    unittest.main()
