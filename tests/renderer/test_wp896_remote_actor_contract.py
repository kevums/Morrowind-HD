from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp896RemoteActorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.actor = (
            ROOT / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.cpp"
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
            ROOT / "tools/stage_owned_goty_remote_actor_rpcs3_wp896.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-remote-actor-rpcs3-wp896.ps1"
        ).read_text(encoding="utf-8-sig")

    def test_scene_tag_is_created_only_after_openmw_places_the_actor(self) -> None:
        placement = self.actor.index("entry.ptr = world.placeObject")
        node = self.actor.index("getBaseNode()", placement)
        tag = self.actor.index("Tes3mpRemoteActorStateSetName", node)
        marker = self.actor.index("OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE", tag)
        self.assertLess(placement, node)
        self.assertLess(node, tag)
        self.assertLess(tag, marker)

    def test_only_exactly_tagged_dynamic_leaves_are_admitted(self) -> None:
        self.assertIn("OpenMWPS3Tes3mpRemoteActor", self.bridge_header)
        self.assertIn("hasNamedStateSet(mState, Tes3mpRemoteActorStateSetName)", self.bridge)
        self.assertIn("leaf._dynamic && !tes3mpRemoteActor", self.bridge)
        self.assertIn("draw.tes3mpRemoteActor = tes3mpRemoteActor", self.bridge)

    def test_native_submission_retains_independent_actor_counters(self) -> None:
        self.assertIn("tes3mpRemoteActorDrawsVisited", self.sink)
        self.assertIn("tes3mpRemoteActorDrawsSubmitted", self.sink)
        self.assertIn("OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER", self.world)
        self.assertIn("resources.tes3mpRemoteActorDrawsSubmitted != 0", self.world)

    def test_stock_peer_mirrors_live_cell_and_has_bounded_timing(self) -> None:
        self.assertIn("--stock-world-anchor-delayed", self.probe)
        self.assertIn("runStockWorldAnchorClient(150000, 15000)", self.probe)
        self.assertIn("targetCell = snapshot.cell", self.probe)
        self.assertIn("position[1] += 96.0F", self.probe)
        self.assertIn("OPENMW_PS3_TES3MP_WORLD_ANCHOR_READY", self.probe)

    def test_staging_and_runner_keep_owner_and_server_boundaries(self) -> None:
        self.assertIn('"owner_content_linked_not_copied": True', self.stage_tool)
        self.assertIn('"owner_source_paths_included": False', self.stage_tool)
        self.assertIn('"distributable": False', self.stage_tool)
        self.assertIn('"physical_hardware_target": False', self.stage_tool)
        self.assertIn("run-owned-goty-session-visible-world-rpcs3-wp895.ps1", self.runner)
        self.assertIn("stock_server_preserved", self.runner)
        self.assertIn("wp896_gate_passed", self.runner)
        self.assertNotIn("Stop-Process -Id $serverPid", self.runner)


if __name__ == "__main__":
    unittest.main()
