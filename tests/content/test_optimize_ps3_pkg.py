from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import optimize_ps3_pkg  # noqa: E402


class OptimizePs3PkgTest(unittest.TestCase):
    def test_replaces_only_accumulator_and_single_publish_conversion(self) -> None:
        source = (
            "def pack():\n"
            '    dataToEncrypt = b""\n'
            "    dataToEncrypt += b'one'\n"
            "\theader.dataSize = len(dataToEncrypt)\n"
            "    encData = crypt(context, dataToEncrypt, header.dataSize)\n"
        )
        optimized = optimize_ps3_pkg.optimize_source(source)
        self.assertIn("dataToEncrypt = bytearray()", optimized)
        self.assertIn(
            "\tdataToEncrypt = bytes(dataToEncrypt)\n"
            "\theader.dataSize = len(dataToEncrypt)",
            optimized,
        )
        self.assertIn("dataToEncrypt += b'one'", optimized)
        self.assertIn(
            "crypt(context, dataToEncrypt, header.dataSize)", optimized
        )

    def test_refuses_unknown_or_ambiguous_host_tool_source(self) -> None:
        for source in (
            "header.dataSize = 0",
            'dataToEncrypt = b""\ndataToEncrypt = b""\n'
            "\theader.dataSize = len(dataToEncrypt)\n",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, "assembly contract changed"):
                    optimize_ps3_pkg.optimize_source(source)


if __name__ == "__main__":
    unittest.main()
