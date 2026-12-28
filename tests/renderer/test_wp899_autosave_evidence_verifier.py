from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.verify_wp899_autosave_mipmap_evidence import verify


class Wp899AutosaveEvidenceVerifierTest(unittest.TestCase):
    def make_evidence(self, root: Path, *, access_violation: bool = False) -> None:
        result = {
            "passed": True,
            "process_alive_after_grace": True,
            "fatal_lines": 0,
            "expected_session_mode": "SinglePlayer",
            "single_player_skipped_network": True,
            "owned_goty_all_masters_loaded": True,
            "cell_activation_observed": True,
            "native_world_readback_passed": True,
        }
        (root / "result.json").write_text(json.dumps(result), encoding="utf-8")
        (root / "TTY.log").write_text(
            "OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=requested frame=162\n"
            "Making a screenshot for saved game 'Autosave'\n"
            "Writing saved game 'Autosave' for character 'player'\n"
            "'Autosave' is saved in 2876.58ms\n"
            "OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=complete frame=162\n",
            encoding="utf-8",
        )
        (root / "RPCS3.log").write_text(
            "VM: Access violation" if access_violation else "clean shutdown window",
            encoding="utf-8",
        )

    def test_accepts_exact_ordered_same_frame_save(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_evidence(root)
            result = verify(root)
            self.assertTrue(result["passed"])
            self.assertEqual(result["requested_frame"], 162)
            self.assertTrue(result["autosave_sequence_ordered"])

    def test_rejects_access_violation_after_save(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_evidence(root, access_violation=True)
            result = verify(root)
            self.assertFalse(result["passed"])
            self.assertFalse(result["access_violation_absent"])


if __name__ == "__main__":
    unittest.main()
