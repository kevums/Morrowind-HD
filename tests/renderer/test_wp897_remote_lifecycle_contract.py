from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp897RemoteLifecycleContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.actor = (
            ROOT / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.cpp"
        ).read_text(encoding="utf-8")
        cls.actor_header = (
            ROOT / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.hpp"
        ).read_text(encoding="utf-8")
        cls.probe = (
            ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
        ).read_text(encoding="utf-8")
        cls.bridge_header = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.world = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.stage_tool = (
            ROOT / "tools/stage_owned_goty_remote_lifecycle_rpcs3_wp897.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-remote-lifecycle-rpcs3-wp897.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.base_runner = (
            ROOT / "scripts/run-owned-goty-remote-actor-rpcs3-wp896.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_stock_peer_publishes_distinct_transform_and_stats_update(self) -> None:
        self.assertIn("--stock-world-lifecycle-delayed", self.probe)
        self.assertIn("runStockWorldAnchorClient(150000, 15000, true)", self.probe)
        ready = self.probe.index("OPENMW_PS3_TES3MP_WORLD_ANCHOR_READY")
        settle = self.probe.index(
            "timedOut(readyAt, LifecycleActorSettleMilliseconds)", ready
        )
        update = self.probe.index(
            "targetPosition.transform.position[1] += 24.0F", settle
        )
        self.assertLess(ready, settle)
        self.assertLess(settle, update)
        self.assertIn("targetPosition.transform.position[1] += 24.0F", self.probe)
        self.assertIn("lifecycleStats.stats[0].current = 73.25F", self.probe)
        self.assertIn("OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE", self.probe)

    def test_engine_marker_requires_applied_motion_and_dynamic_stats(self) -> None:
        update = self.actor.index("void reportLifecycleUpdateIfReady")
        transform = self.actor.index("targetMoved", update)
        stats = self.actor.index("statsChanged", transform)
        applied = self.actor.index("positionApplied", stats)
        health = self.actor.index("getDynamic(0).getCurrent()", applied)
        marker = self.actor.index("OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE", health)
        self.assertLess(transform, stats)
        self.assertLess(stats, applied)
        self.assertLess(applied, health)
        self.assertLess(health, marker)
        self.assertIn("lifecycleUpdates", self.actor_header)

    def test_updated_actor_provenance_reaches_native_submission(self) -> None:
        self.assertIn("OpenMWPS3Tes3mpRemoteActorUpdated", self.bridge_header)
        self.assertIn("tes3mpRemoteActorUpdated", self.bridge)
        self.assertIn("tes3mpRemoteActorUpdatedDrawsVisited", self.sink)
        self.assertIn("tes3mpRemoteActorUpdatedDrawsSubmitted", self.sink)
        self.assertIn("OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER", self.world)

    def test_disconnect_releases_actor_and_reports_empty_registry(self) -> None:
        disconnect = self.actor.index("void consumeDisconnects")
        release = self.actor.index("releaseEntry(*entry, false)", disconnect)
        cleared = self.actor.index("!entry->occupied", release)
        marker = self.actor.index("OPENMW_PS3_TES3MP_REMOTE_ACTOR_DISCONNECT", cleared)
        self.assertLess(release, cleared)
        self.assertLess(cleared, marker)
        self.assertIn("lifecycleDisconnectRemovals", self.actor_header)

    def test_runner_inherits_wp896_and_preserves_nonhardware_boundaries(self) -> None:
        self.assertIn("run-owned-goty-remote-actor-rpcs3-wp896.ps1", self.runner)
        self.assertIn("--stock-world-lifecycle-delayed", self.runner)
        self.assertIn("wp896_gate_passed", self.runner)
        self.assertIn("stock_server_preserved", self.runner)
        self.assertIn("wp897_gate_passed", self.runner)
        self.assertIn("'--stock-world-lifecycle-delayed'", self.base_runner)
        self.assertNotIn("Stop-Process -Id $serverPid", self.runner)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage_tool)
        self.assertIn('"owner_source_paths_included": False', self.stage_tool)
        self.assertIn('"physical_hardware_target": False', self.stage_tool)
        self.assertIn('"distributable": False', self.stage_tool)


if __name__ == "__main__":
    unittest.main()
