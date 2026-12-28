from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/wp1180-vgamepad-new-game-feedback.py"
SPEC = importlib.util.spec_from_file_location("wp1180_vgamepad_feedback", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class HandoffMarkerTest(unittest.TestCase):
    def test_missing_or_partial_marker_is_not_complete(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "handoff.txt"
            self.assertFalse(MODULE.handoff_marker_complete(marker))
            marker.write_bytes(b"x" * (MODULE.HANDOFF_COMPLETE_BYTES - 1))
            self.assertFalse(MODULE.handoff_marker_complete(marker))

    def test_complete_marker_is_detected_from_metadata_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "handoff.txt"
            marker.write_bytes(b"x" * MODULE.HANDOFF_COMPLETE_BYTES)
            self.assertTrue(MODULE.handoff_marker_complete(marker))


if __name__ == "__main__":
    unittest.main()
