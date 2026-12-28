from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp950_parse_options_trace import analyze as analyze_parse
from tools.analyze_wp954_defaults_settings_trace import analyze as analyze_defaults


ROOT = Path(__file__).resolve().parents[2]
PHYSICAL_CAPTURE = ROOT / "reports/runtime/wp951-wp953-hardware-xmb-0001"


class Wp954DirectDefaultSettingsTest(unittest.TestCase):
    def test_physical_batch_stopped_exactly_at_default_settings_load(self) -> None:
        result = analyze_parse(
            PHYSICAL_CAPTURE / "openmw_ps3_wp951_parse_options_trace.txt",
            PHYSICAL_CAPTURE / "openmw_ps3_wp951_exception.txt",
        )
        self.assertEqual(result["classification"], "settings_begin_no_next_stage")
        self.assertEqual(
            result["exception"]["message"],
            'No default settings file found! Make sure the file "defaults.bin" was properly installed.',
        )

    def test_defaults_decoder_accepts_complete_direct_read(self) -> None:
        values = (0, 29, 1, 1, 61004, 1, 483, 1, 34, 1, 483)
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "defaults.txt"
            trace.write_text(
                "".join(
                    "OPENMW_PS3_DEFAULTS_SETTINGS schema=1 variant=954 "
                    f"sequence={sequence} value={value}\n"
                    for sequence, value in enumerate(values, 1)
                ),
                encoding="utf-8",
                newline="\n",
            )
            result = analyze_defaults(trace)
        self.assertTrue(result["parser"]["valid"])
        self.assertTrue(result["direct_default_read_passed"])
        self.assertEqual(result["native_bytes"], 61004)
        self.assertEqual(result["initialized_settings"], 483)

    def test_overlay_bypasses_metadata_only_when_native_read_succeeds(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp954-ps3-direct-default-settings-read.patch"
        ).read_text(encoding="utf-8")
        header = (ROOT / "platform/ps3/renderer/GameShellBootstrap.hpp").read_text(
            encoding="utf-8"
        )
        source = (ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn("metadataExists = std::filesystem::exists", overlay)
        self.assertIn("if (!defaultsReadable)", overlay)
        self.assertIn("runtimeFileReadable", overlay)
        self.assertIn("DefaultsSettingsStage", header)
        self.assertIn("wp954-direct-defaults.enabled", source)

    def test_stage_and_runner_lock_one_exact_wp954_image(self) -> None:
        expected_hash = (
            "a7fde53baa96a1df9520578d95184270039ce3264930b7618b1af8eaf0a890f2"
        )
        stager = (
            ROOT / "tools/stage_owned_goty_direct_default_settings_rpcs3_wp954.py"
        ).read_text(encoding="utf-8")
        runner = (
            ROOT / "scripts/run-owned-goty-direct-default-settings-rpcs3-wp954.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn(expected_hash, stager)
        self.assertIn(expected_hash, runner)
        self.assertIn("wp954-direct-defaults.enabled", stager)
        self.assertIn("defaults_native_bytes", runner)


if __name__ == "__main__":
    unittest.main()
