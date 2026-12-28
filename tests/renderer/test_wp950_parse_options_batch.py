from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp942_engine_trace import analyze as analyze_engine
from tools.analyze_wp948_sdl_video_trace import analyze as analyze_video
from tools.analyze_wp950_parse_options_trace import analyze as analyze_parse


ROOT = Path(__file__).resolve().parents[2]
PHYSICAL_CAPTURE = ROOT / "reports/runtime/wp949-hardware-xmb-0001"


class Wp950ParseOptionsBatchTest(unittest.TestCase):
    def test_wp949_physical_completed_sdl_and_exited_inside_parse_options(self) -> None:
        video = analyze_video(PHYSICAL_CAPTURE / "openmw_ps3_wp948_sdl_video_trace.txt")
        self.assertTrue(video["parser"]["valid"])
        self.assertEqual(video["classification"], "video_initialization_completed")
        engine = analyze_engine(PHYSICAL_CAPTURE / "openmw_ps3_wp942_engine_trace.txt")
        self.assertTrue(engine["parser"]["valid"])
        self.assertEqual(engine["last_stage"]["stage"], "wrap_return")
        self.assertEqual(engine["last_stage"]["value"], 1)
        self.assertEqual(engine["records"][-2]["stage"], "parse_options_begin")

    def test_parse_decoder_accepts_every_exact_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            for last in range(1, 31):
                trace = Path(temporary) / f"trace-{last}.txt"
                trace.write_text(
                    "".join(
                        "OPENMW_PS3_PARSE_OPTIONS schema=1 variant=951 "
                        f"sequence={sequence} value=1\n"
                        for sequence in range(1, last + 1)
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
                result = analyze_parse(trace)
                self.assertTrue(result["parser"]["valid"])
                if last == 30:
                    self.assertEqual(result["classification"], "parse_options_completed")
                else:
                    self.assertTrue(result["classification"].endswith("_no_next_stage"))

    def test_parse_decoder_reads_exact_exception_message(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "trace.txt"
            trace.write_text(
                "OPENMW_PS3_PARSE_OPTIONS schema=1 variant=952 sequence=1 value=952\n",
                encoding="utf-8",
                newline="\n",
            )
            exception = Path(temporary) / "exception.txt"
            message = "filesystem error: current path unavailable"
            exception.write_text(
                f"OPENMW_PS3_EXCEPTION schema=1 variant=952 bytes={len(message)}\n"
                f"{message}\n",
                encoding="utf-8",
                newline="\n",
            )
            result = analyze_parse(trace, exception)
            self.assertTrue(result["exception"]["valid"])
            self.assertEqual(result["exception"]["message"], message)

    def test_overlay_and_native_contract_cover_all_batch_variants(self) -> None:
        overlay = (
            ROOT / "overlays/openmw-0.51.0/wp950-ps3-parse-options-trace-and-path-variants.patch"
        ).read_text(encoding="utf-8")
        header = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.hpp"
        ).read_text(encoding="utf-8")
        source = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        for variant in ("wp951", "wp952", "wp953"):
            self.assertIn(variant, source.casefold())
        self.assertIn("ParseOptionsStage", header)
        self.assertIn("recordFatalException", header)
        self.assertIn('std::filesystem::path("/app_home")', overlay)
        self.assertIn('Debug::setupLogging("/dev_hdd0/tmp"', overlay)
        self.assertIn("std::error_code error", overlay)


if __name__ == "__main__":
    unittest.main()
