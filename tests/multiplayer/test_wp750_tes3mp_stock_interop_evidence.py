from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/multiplayer/wp750-tes3mp-stock-interoperability.json"


class Wp750Tes3mpStockInteropEvidenceTest(unittest.TestCase):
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

    def test_cell_peer_passes_exact_remote_state(self) -> None:
        self.assertIn(
            "OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=peer", self.tty
        )
        for marker in (
            "remote_guid=1",
            "remote_identity=1",
            "remote_position=1",
            "remote_cell=1",
            "registry=1",
            "malformed=0",
            "losses=0",
        ):
            self.assertIn(marker, self.tty)
        self.assertIn("OPENMW_PS3_TES3MP_INTEROP_END role=peer failures=0", self.tty)

    def test_native_anchor_passes_reverse_state_and_disconnect(self) -> None:
        self.assertIn(
            "OPENMW_PS3_TES3MP_INTEROP_RESULT passed=1 role=anchor",
            self.anchor,
        )
        self.assertIn("remote_identity=1", self.anchor)
        self.assertIn("remote_position=1", self.anchor)
        self.assertIn("remote_cell=1", self.anchor)
        self.assertIn("remote_disconnect=1", self.anchor)
        self.assertIn("registry=0", self.anchor)
        self.assertIn("malformed=0", self.anchor)
        self.assertIn("losses=0", self.anchor)

    def test_official_server_admits_and_names_both_players(self) -> None:
        self.assertEqual(self.server.count("Client was allowed to connect"), 2)
        self.assertIn("New player is named Native Tester", self.server)
        self.assertIn("New player is named Cell Tester", self.server)
        self.assertNotIn("Have not completed handshake", self.server)
        self.assertNotIn("Client was not allowed to connect", self.server)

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

    def test_probe_and_runner_keep_distinct_bounded_roles(self) -> None:
        probe = (
            ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
        ).read_text(encoding="utf-8")
        runner = (ROOT / "scripts/run-probe-rpcs3.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn("--stock-anchor", probe)
        self.assertIn("--stock-interop", probe)
        self.assertIn("OPENMW_PS3_TES3MP_INTEROP_RESULT", probe)
        self.assertIn("tes3mpinterop", runner)

    def test_emulator_result_is_not_physical_or_full_game_evidence(self) -> None:
        physical = self.report["tests"]["physical_ps3"]
        self.assertTrue(physical["required"])
        self.assertFalse(physical["passed"])
        claims = self.report["claims_not_made"]
        self.assertIn("a remote OpenMW actor rendered on physical PS3", claims)
        self.assertIn("the cumulative OpenMW game reached RPCS3 application entry", claims)


if __name__ == "__main__":
    unittest.main()
