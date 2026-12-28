from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/multiplayer/wp755-tes3mp-dynamic-stats.json"


class Wp755Tes3mpDynamicStatsEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.evidence = ROOT / cls.report["tests"]["official_server_cell_rpcs3"][
            "evidence"
        ]
        cls.tty = (cls.evidence / "TTY.log").read_text(encoding="utf-8")
        cls.anchor = (cls.evidence / "native-anchor.txt").read_text(
            encoding="utf-8"
        )
        cls.server = (cls.evidence / "official-server.txt").read_text(
            encoding="utf-8"
        )
        cls.result = (cls.evidence / "result.txt").read_text(encoding="utf-8")

    def test_cell_peer_passes_exact_remote_vitality(self) -> None:
        marker = "OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=peer"
        self.assertIn(marker, self.tty)
        for field in (
            "stats=1",
            "cell_state=1",
            "requests=4",
            "responses=4",
            "request_failures=0",
            "remote_identity=1",
            "remote_stats=1",
            "remote_position=1",
            "remote_cell=1",
            "registry=1",
            "stats_receives=2",
            "malformed=0",
            "losses=0",
        ):
            self.assertIn(field, self.tty)
        self.assertIn(
            "OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=0", self.tty
        )

    def test_native_anchor_passes_delta_and_disconnect(self) -> None:
        marker = "OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=anchor"
        self.assertIn(marker, self.anchor)
        for field in (
            "stats=1",
            "cell_state=1",
            "requests=4",
            "responses=4",
            "remote_identity=1",
            "remote_stats=1",
            "remote_position=1",
            "remote_cell=1",
            "remote_disconnect=1",
            "registry=0",
            "stats_receives=3",
            "malformed=0",
            "losses=0",
        ):
            self.assertIn(field, self.anchor)

    def test_official_server_registers_both_loaded_cells(self) -> None:
        self.assertEqual(self.server.count("Client was allowed to connect"), 2)
        self.assertIn("New player is named Native Tester", self.server)
        self.assertIn("New player is named Cell Tester", self.server)
        self.assertIn(
            "Received ID_PLAYER_CELL_STATE from Native Tester", self.server
        )
        self.assertIn(
            "Received ID_PLAYER_CELL_STATE from Cell Tester", self.server
        )
        self.assertIn("Started information exchange with Native Tester", self.server)
        self.assertIn("Finished information exchange with Native Tester", self.server)
        self.assertNotIn("Client was not allowed to connect", self.server)
        self.assertNotIn("Have not completed handshake", self.server)

    def test_runner_completed_without_guest_failures(self) -> None:
        self.assertIn("probe_kind=tes3mpinterop", self.result)
        self.assertIn("internet_enabled=True", self.result)
        self.assertIn("timed_out=false", self.result)
        self.assertIn("probe_completed=true", self.result)
        self.assertIn("guest_failures=0", self.result)

    def test_retained_raw_evidence_matches_recorded_hashes(self) -> None:
        recorded = self.report["tests"]["official_server_cell_rpcs3"][
            "evidence_sha256"
        ]
        for name, expected in recorded.items():
            actual = hashlib.sha256((self.evidence / name).read_bytes()).hexdigest()
            self.assertEqual(actual, expected)

    def test_production_codec_and_engine_bridge_are_retained(self) -> None:
        state = (
            ROOT / "platform/ps3/multiplayer/Tes3mpPlayerState.cpp"
        ).read_text(encoding="utf-8")
        bridge = (
            ROOT / "platform/ps3/multiplayer/Tes3mpGameplayBridge.cpp"
        ).read_text(encoding="utf-8")
        remote = (
            ROOT / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.cpp"
        ).read_text(encoding="utf-8")
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp755-tes3mp-dynamic-stats.patch"
        ).read_text(encoding="utf-8")
        self.assertIn("writeReversedDynamicStat", state)
        self.assertIn("ID_PLAYER_STATS_DYNAMIC", state)
        self.assertIn("writePlayerCellState", state)
        self.assertIn("sendLocalStatsDynamic", bridge)
        self.assertIn("PlayerCellStateAction::Load", bridge)
        self.assertIn("source.modifier - source.base", remote)
        self.assertIn("publishLocalPlayerStatsDynamic", overlay)

    def test_hardware_and_full_world_results_remain_pending(self) -> None:
        physical = self.report["tests"]["physical_ps3"]
        self.assertTrue(physical["required"])
        self.assertFalse(physical["passed"])
        package = self.report["hardware_package"]
        self.assertTrue(package["raw_inventory_verified"])
        self.assertFalse(package["physical_run_completed"])
        claims = self.report["claims_not_made"]
        self.assertIn(
            "dynamic stats were applied inside a live rendered OpenMW world",
            claims,
        )
        self.assertIn(
            "the cumulative OpenMW game reached RPCS3 application entry", claims
        )


if __name__ == "__main__":
    unittest.main()
