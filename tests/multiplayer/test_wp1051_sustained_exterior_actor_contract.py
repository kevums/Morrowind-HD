from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1051SustainedExteriorActorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.actor = (
            ROOT
            / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.cpp"
        ).read_text(encoding="utf-8")
        cls.anchor = (
            ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
        ).read_text(encoding="utf-8")
        cls.osg = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.lifecycle_runner = (
            ROOT
            / "scripts/run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1"
        ).read_text(encoding="utf-8")

    def test_anchor_has_bounded_six_epoch_exterior_mode(self) -> None:
        self.assertIn(
            "--stock-world-lifecycle-exterior-sustained", self.anchor
        )
        self.assertIn(
            "165000, 15000, true, true, 6, 8000", self.anchor
        )
        self.assertIn("SustainedLifecycleDeltaY = 4.0F", self.anchor)
        self.assertIn(
            "OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE_WAIT", self.anchor
        )
        self.assertIn(
            'endpoint.accountPassword = "openmw-ps3-wp1051-diagnostic"',
            self.anchor,
        )
        self.assertNotIn("WORLD_STALE_REMOTE_IGNORED", self.anchor)
        self.assertIn("updates_completed=%u updates_expected=%u", self.anchor)

    def test_engine_reports_only_applied_transform_and_stats(self) -> None:
        self.assertIn("reportSustainedUpdateIfReady", self.actor)
        self.assertIn("positionApplied = true", self.actor)
        self.assertIn("statsApplied", self.actor)
        self.assertIn(
            "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUSTAINED_UPDATE", self.actor
        )
        self.assertIn("SustainedActorExpectedUpdates = 6", self.actor)

    def test_rsx_takes_first_and_last_present_absent_pairs(self) -> None:
        self.assertIn(
            "Tes3mpSustainedActorExpectedReadbackPairs = 2", self.rsx
        )
        self.assertIn("capture_epochs=1,6", self.rsx)
        self.assertIn(
            "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_READBACK", self.rsx
        )
        self.assertIn("epoch_%u_present.ppm", self.rsx)
        self.assertIn("epoch_%u_absent.ppm", self.rsx)

    def test_suppression_reporting_rearms_between_pairs(self) -> None:
        self.assertIn("if (!suppressTes3mpRemoteActor)", self.osg)
        self.assertIn(
            "mReportedTes3mpRemoteActorSuppressed = false", self.osg
        )

    def test_native_ppm_writer_batches_one_write_per_scanline(self) -> None:
        self.assertIn("std::vector<unsigned char> rgbRow", self.rsx)
        self.assertIn("std::fwrite(rgbRow.data(), 1", self.rsx)
        self.assertNotIn("std::fwrite(rgb, sizeof(rgb), 1, image)", self.rsx)

    def test_base_lifecycle_gate_uses_sustained_delta(self) -> None:
        self.assertIn("$expectedLifecycleDelta", self.lifecycle_runner)
        self.assertIn(
            "--stock-world-lifecycle-exterior-sustained",
            self.lifecycle_runner,
        )
        self.assertIn("4.0", self.lifecycle_runner)


if __name__ == "__main__":
    unittest.main()
