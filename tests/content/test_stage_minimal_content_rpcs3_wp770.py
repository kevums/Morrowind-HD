from __future__ import annotations

import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import stage_minimal_content_rpcs3_wp770 as stage_wp770  # noqa: E402


class StageMinimalContentRpcs3Wp770Test(unittest.TestCase):
    def test_manifest_parser_is_strict_and_preserves_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            manifest = Path(temporary) / "SHA256SUMS"
            manifest.write_text(
                f"{'a' * 64}  ./USRDIR/EBOOT.BIN\n"
                f"{'b' * 64}  ./USRDIR/openmw/openmw.cfg\n",
                encoding="utf-8",
            )
            self.assertEqual(
                stage_wp770.parse_manifest(manifest),
                [
                    ("a" * 64, Path("USRDIR/EBOOT.BIN")),
                    ("b" * 64, Path("USRDIR/openmw/openmw.cfg")),
                ],
            )
            manifest.write_text(
                f"{'a' * 64}  ./../escape\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "unsafe manifest path"):
                stage_wp770.parse_manifest(manifest)

    def test_manifest_parser_rejects_duplicates_and_backslashes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            manifest = Path(temporary) / "SHA256SUMS"
            manifest.write_text(
                f"{'a' * 64}  ./same\n{'b' * 64}  ./same\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate manifest path"):
                stage_wp770.parse_manifest(manifest)
            manifest.write_text(
                f"{'a' * 64}  ./USRDIR\\EBOOT.BIN\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "backslash"):
                stage_wp770.parse_manifest(manifest)

    def test_diagnostic_config_block_is_exact_and_single_use(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary) / "openmw.cfg"
            config.write_text("resources=./resources\r\n", encoding="utf-8")
            stage_wp770.append_diagnostic_config(config)
            text = config.read_text(encoding="utf-8")
            self.assertIn('data="/app_home/smoke"\n', text)
            self.assertIn("content=OpenMWPS3Smoke.omwgame\n", text)
            self.assertIn("tes3mp-host=127.0.0.1\n", text)
            self.assertIn("tes3mp-port=25565\n", text)
            with self.assertRaisesRegex(ValueError, "already present"):
                stage_wp770.append_diagnostic_config(config)


if __name__ == "__main__":
    unittest.main()
