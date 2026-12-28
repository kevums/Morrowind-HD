import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import patch_menu_upgrade_isolation_wp1292 as subject


def fixture(code_contains_key=False):
    data = bytearray(128)
    data[:6] = b"\x7fELF\x02\x02"
    strings = b"".join(old.encode() + b"\0" for old, _, count in subject.replacements() for _ in range(count))
    data.extend(strings)
    section_offset = len(data)
    data.extend(b"\0" * 128)
    struct.pack_into(">Q", data, 40, section_offset)
    struct.pack_into(">HH", data, 58, 64, 2)
    struct.pack_into(">IIQQQQIIQQ", data, section_offset, 0, 1, 4, 0,
                     128 if code_contains_key else 64, len(strings) if code_contains_key else 16, 0, 0, 1, 0)
    return bytes(data)


class MenuUpgradeIsolationTests(unittest.TestCase):
    def run_patch(self, data):
        with patch.object(subject, "EXPECTED_INPUT_SHA256", hashlib.sha256(data).hexdigest()):
            return subject.patch(data)

    def test_retained_files_cannot_satisfy_new_executable_probes(self):
        data = fixture()
        modified, records, code = self.run_patch(data)
        self.assertEqual(len(data), len(modified))
        for begin, end in code:
            self.assertEqual(data[begin:end], modified[begin:end])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in subject.LEGACY_ROUTE_NAMES:
                (root / name).write_bytes(b"retained from prior install")
            for record in records:
                if record["old"].startswith(subject.PREFIX):
                    self.assertTrue((root / record["old"].removeprefix(subject.PREFIX)).is_file())
                    self.assertFalse((root / record["new"].removeprefix(subject.PREFIX)).exists())
                    self.assertNotIn(record["old"].encode(), modified)
            self.assertEqual(len(list(root.iterdir())), 7)

    def test_mutated_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "identity drifted"):
            subject.patch(fixture())

    def test_replacement_in_code_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "overlaps executable"):
            self.run_patch(fixture(code_contains_key=True))

    def test_duplicate_and_missing_strings_are_rejected(self):
        data = fixture()
        first = subject.replacements()[0][0].encode()
        for invalid in (data + first + b"\0", data.replace(first, b"x" * len(first))):
            with self.subTest(size=len(invalid)), self.assertRaisesRegex(ValueError, "replacement shape"):
                self.run_patch(invalid)

    def test_invalid_section_table_is_rejected(self):
        data = bytearray(fixture())
        struct.pack_into(">Q", data, 40, len(data) + 1)
        with self.assertRaisesRegex(ValueError, "section table"):
            self.run_patch(bytes(data))


if __name__ == "__main__":
    unittest.main()
