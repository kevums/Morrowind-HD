#!/usr/bin/env python3
"""Create the save-safe WP1284 SBS-versus-frame-packed isolation stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1251-hardware-freeze-isolation-save-safe"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1284-sbs-freeze-isolation-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1284-sbs-freeze-isolation.xml"
BASE_MANIFEST_SHA256 = "39a65fc47b3b29d1d77a52347c4224db129263f0bba7ed66c07f266003914d25"
EBOOT_SHA256 = "fca7fbf5ad81849658383bc303656d20cbe232f548af773bb856b1144cc5cb29"
RAW_ELF_SHA256 = "352c23901fb340473caadabd5d4d2e95873a51f7db536e8db5842a52e80533b9"
SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
FRAME_PACKED_SENTINEL = Path("USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
TIMING_SENTINEL = Path("USRDIR/openmw/wp1211-world-phase-timing.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")
SBS_SENTINEL_TEXT = (
    "WP1284 force 1080p side-by-side to supersede the retained frame-packed request.\n"
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1284 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1251 freeze-isolation base drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    eboot = stage / "USRDIR/EBOOT.BIN"
    settings = stage / SETTINGS
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP1216 cursor EBOOT drifted")
    if stage_wp939.sha256_file(settings) != SETTINGS_SHA256:
        raise ValueError("WP1216 production settings drifted")
    if stage_wp939.sha256_file(layout) != LAYOUT_SHA256:
        raise ValueError("WP1216 display-settings layout drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("retained WP1204 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("WP1284 SBS request sentinel unexpectedly exists in the base")
    if (stage / TIMING_SENTINEL).exists():
        raise ValueError("timing sentinel must not enter the hardware package")

    sbs_sentinel = stage / SBS_SENTINEL
    sbs_sentinel.write_text(SBS_SENTINEL_TEXT, encoding="utf-8", newline="\n")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1284 SBS Freeze Isolation",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1284 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1284 hardware update contains game or mod content")

    entries = stage_wp939.manifest_for(stage)
    manifest = building / "PAYLOAD-SHA256SUMS"
    manifest.write_text(
        "".join(f"{digest}  ./{path.as_posix()}\n" for digest, path in entries),
        encoding="utf-8",
        newline="\n",
    )
    result_path = building / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result.update(
        {
            "work_package": "WP-1284-SBS-FREEZE-ISOLATION",
            "source_work_package": "WP-1251-HARDWARE-FREEZE-ISOLATION",
            "title": "OpenMW PS3 WP1284 SBS Freeze Isolation",
            "version": "02.30",
            "raw_elf_sha256": RAW_ELF_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": eboot.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "sbs_sentinel_sha256": stage_wp939.sha256_file(sbs_sentinel),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "isolation_baseline": "exact WP1251/WP1216 EBOOT and payload with only PARAM.SFO plus the existing SBS request sentinel added",
            "wp1251_black_screen_console_freeze": True,
            "post_wp1216_loading_changes_included": False,
            "ps3_software_cursor_enabled": True,
            "ps3_software_cursor_renderer": "rsx_fixed_ui",
            "ps3_display_settings_ui": True,
            "frame_packed_request_retained": True,
            "side_by_side_1080p_request": True,
            "side_by_side_request_supersedes_frame_packed": True,
            "stereo_ui_mrt": True,
            "stereo_depth_scaler": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_runtime_stability": "pending_wp1284_hardware_check",
        }
    )
    result_path.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    building.rename(output_root)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
