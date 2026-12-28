from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools.analyze_wp946_sdl_initialization_trace import analyze as analyze_sdl
from tools.analyze_wp948_sdl_video_trace import analyze as analyze_video


ROOT = Path(__file__).resolve().parents[2]
PHYSICAL_CAPTURE = ROOT / "reports/runtime/wp947-hardware-xmb-0001"


class Wp948SdlNativeDisplayTest(unittest.TestCase):
    def test_wp947_physical_trace_localizes_video_nonreturn(self) -> None:
        result = analyze_sdl(
            PHYSICAL_CAPTURE / "openmw_ps3_wp946_sdl_initialization_trace.txt"
        )
        self.assertTrue(result["parser"]["valid"])
        self.assertEqual(result["classification"], "video_entered_no_return")
        self.assertEqual(result["last_stage"]["sequence"], 2)
        self.assertEqual(result["last_stage"]["value"], 1048608)

    def test_video_decoder_accepts_every_exact_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            for last in range(1, 32):
                trace = Path(temporary) / f"trace-{last}.txt"
                trace.write_text(
                    "".join(
                        "OPENMW_PS3_SDL_VIDEO schema=1 "
                        f"sequence={sequence} value=0\n"
                        for sequence in range(1, last + 1)
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
                result = analyze_video(trace)
                self.assertTrue(result["parser"]["valid"])
                if last == 31:
                    self.assertEqual(
                        result["classification"], "video_initialization_completed"
                    )
                else:
                    self.assertTrue(result["classification"].endswith("_no_next_stage"))

    def test_video_decoder_rejects_reordered_or_duplicate_sequences(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "invalid.txt"
            trace.write_text(
                "OPENMW_PS3_SDL_VIDEO schema=1 sequence=1 value=0\n"
                "OPENMW_PS3_SDL_VIDEO schema=1 sequence=3 value=0\n"
                "OPENMW_PS3_SDL_VIDEO schema=1 sequence=2 value=0\n",
                encoding="utf-8",
                newline="\n",
            )
            result = analyze_video(trace)
            self.assertFalse(result["parser"]["valid"])
            self.assertEqual(result["classification"], "invalid_trace")

    def test_video_decoder_decodes_signed_hook_and_native_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            trace = Path(temporary) / "dimensions.txt"
            trace.write_text(
                "".join(
                    "OPENMW_PS3_SDL_VIDEO schema=1 "
                    f"sequence={sequence} value={value}\n"
                    for sequence, value in (
                        [(sequence, 0) for sequence in range(1, 19)]
                        + [(19, -1), (20, 83886800)]
                    )
                ),
                encoding="utf-8",
                newline="\n",
            )
            result = analyze_video(trace)
            self.assertTrue(result["parser"]["valid"])
            self.assertEqual(result["records"][18]["value"], -1)
            self.assertEqual(result["native_dimensions"], {"width": 1280, "height": 720})

    def test_external_rsx_sdl_adopts_native_surface_without_video_state_queries(self) -> None:
        overlay = (
            ROOT
            / "overlays/sdl2-psl1ght-2.31.0/wp948-native-display-adoption-and-video-trace.patch"
        ).read_text(encoding="utf-8")
        bootstrap = (
            ROOT / "platform/ps3/renderer/GameShellBootstrap.cpp"
        ).read_text(encoding="utf-8")
        builder = (
            ROOT / "scripts/build-sdl2-external-rsx-wp480.sh"
        ).read_text(encoding="utf-8")
        self.assertIn("openmw_ps3_sdl_native_display_mode", overlay)
        self.assertIn("openmw_ps3_sdl_native_display_mode", bootstrap)
        self.assertIn("frameSurface()", bootstrap)
        self.assertIn("videoGetState|videoGetResolution", builder)
        self.assertIn("queries stale native video state", builder)
        self.assertIn("openmw_ps3_wp948_sdl_video_trace.txt", overlay)

    def test_wp948_accepted_rpcs3_gate_is_exact(self) -> None:
        evidence = ROOT / (
            "reports/runtime/wp948-owned-goty-sdl-native-display-rpcs3-0001"
        )
        result = json.loads((evidence / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(result["wp948_gate_passed"])
        self.assertTrue(result["sdl_native_display_mode_adopted"])
        self.assertTrue(result["sdl_video_initialization_completed"])
        self.assertEqual(result["sdl_video_trace_record_count"], 31)
        self.assertEqual(result["native_world_present_geometry_uploads"], 339)
        self.assertEqual(result["native_world_readback_nonblack_pixels"], 7753)
        trace = analyze_video(evidence / "openmw_ps3_wp948_sdl_video_trace.txt")
        self.assertEqual(trace["classification"], "video_initialization_completed")
        self.assertEqual(trace["native_dimensions"], {"width": 1280, "height": 720})
        self.assertEqual(
            trace["source"]["sha256"],
            "62c970f23fe7bbbf5807e24c8b6a55bf730c40adf668406161058c3dd6560314",
        )

    def test_wp949_package_is_exact_single_player_and_has_all_icons(self) -> None:
        package = ROOT / (
            "artifacts/updates/wp949-v1.80-single-player-sdl-native-display/"
            "openmw-ps3-wp949-v1.80-single-player-sdl-native-display-update.gnpdrm.pkg"
        )
        self.assertEqual(package.stat().st_size, 26610304)
        self.assertEqual(
            hashlib.sha256(package.read_bytes()).hexdigest(),
            "2b17a0ccbd82557d0614d76dacc04c753ec5a8d2c75769158e1331a1057fe5b5",
        )
        stager = (
            ROOT / "tools/stage_physical_sdl_native_display_wp949.py"
        ).read_text(encoding="utf-8")
        packager = (
            ROOT / "scripts/package-physical-sdl-native-display-wp949.sh"
        ).read_text(encoding="utf-8")
        shared_stager = (
            ROOT / "tools/stage_physical_video_handoff_wp939.py"
        ).read_text(encoding="utf-8")
        self.assertIn('work_package="WP-949"', stager)
        self.assertIn('version="01.80"', stager)
        self.assertIn("durable_sdl_video_trace", stager)
        self.assertIn("a310a8d8d7af4c5f", packager)
        for icon in ("ICON0.PNG", "ICON1.PAM", "PIC1.PNG", "SND0.AT3"):
            self.assertIn(icon, shared_stager)


if __name__ == "__main__":
    unittest.main()
