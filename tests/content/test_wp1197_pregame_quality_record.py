import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools/write_ps3_pregame_quality_record_wp1197.py"
SPEC = importlib.util.spec_from_file_location("wp1197_record", TOOL_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PreGameQualityRecordContract(unittest.TestCase):
    def setUp(self) -> None:
        self.balanced = bytes.fromhex(
            "4f4d50490500100000150140a794c7d1"
        )

    def test_rewrites_only_quality_and_crc_fields(self) -> None:
        for preset, expected_code in MODULE.QUALITY_CODES.items():
            with self.subTest(preset=preset):
                rewritten = MODULE.rewrite_quality(self.balanced, preset)
                MODULE.validate_record(rewritten)
                self.assertEqual(rewritten[:11], self.balanced[:11])
                self.assertEqual(rewritten[11] & 0x3F, self.balanced[11] & 0x3F)
                self.assertEqual(rewritten[11] >> 6, expected_code)

    def test_known_records_have_valid_distinct_crc_values(self) -> None:
        records = {
            preset: MODULE.rewrite_quality(self.balanced, preset)
            for preset in MODULE.QUALITY_CODES
        }
        self.assertEqual(len(set(records.values())), 3)
        self.assertEqual(records["balanced"], self.balanced)
        for record in records.values():
            self.assertEqual(
                int.from_bytes(record[12:16], "little"), MODULE.crc32(record)
            )

    def test_rejects_corrupt_or_legacy_input(self) -> None:
        corrupt = bytearray(self.balanced)
        corrupt[9] ^= 1
        with self.assertRaisesRegex(ValueError, "CRC"):
            MODULE.rewrite_quality(bytes(corrupt), "quality")
        legacy = bytearray(self.balanced)
        legacy[4:6] = (4).to_bytes(2, "little")
        legacy[12:16] = MODULE.crc32(legacy).to_bytes(4, "little")
        with self.assertRaisesRegex(ValueError, "version 5"):
            MODULE.rewrite_quality(bytes(legacy), "quality")

    def test_cli_writes_a_valid_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.bin"
            output = Path(directory) / "quality.bin"
            source.write_bytes(self.balanced)
            completed = subprocess.run(
                [
                    sys.executable,
                    str(TOOL_PATH),
                    "--input",
                    str(source),
                    "--output",
                    str(output),
                    "--preset",
                    "quality",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            result = json.loads(completed.stdout)
            self.assertEqual(result["preset"], "quality")
            self.assertEqual(result["quality_code"], 2)
            MODULE.validate_record(output.read_bytes())


if __name__ == "__main__":
    unittest.main()
