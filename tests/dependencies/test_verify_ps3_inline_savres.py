from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import verify_ps3_inline_savres as savres  # noqa: E402


class FakeProcess:
    def __init__(self, output: str, returncode: int = 0) -> None:
        self.stdout = io.StringIO(output)
        self.returncode = returncode

    def communicate(self) -> tuple[str, str]:
        return "", ""


class InlineSavresVerifierTest(unittest.TestCase):
    def scan(self, output: str) -> list[str]:
        with mock.patch.object(
            savres.subprocess,
            "Popen",
            return_value=FakeProcess(output),
        ):
            return savres.find_savres_branches(Path("ppu-objdump"), Path("openmw"))

    def test_rejects_direct_fpr_save_and_restore_branches(self) -> None:
        output = """
 1456d74: 48 d9 48 11  bl 21eb584 <._savef29>
 145707c: 48 d9 45 54  b 21eb5d0 <._restf29>
"""
        self.assertEqual(len(self.scan(output)), 2)

    def test_rejects_long_branch_wrappers_for_gpr_helpers(self) -> None:
        output = """
 1e0db8: 48 40 a6 dd  bl 5eb494 <00017936.long_branch._saveg25>
"""
        self.assertEqual(len(self.scan(output)), 1)

    def test_accepts_inline_saves_and_helper_symbol_definitions(self) -> None:
        output = """
00000000021eb584 <._savef29>:
 1456d58: f8 01 00 10  std r0,16(r1)
 1456d5c: db a1 ff e8  stfd f29,-24(r1)
 145707c: 4e 80 00 20  blr
"""
        self.assertEqual(self.scan(output), [])


if __name__ == "__main__":
    unittest.main()
