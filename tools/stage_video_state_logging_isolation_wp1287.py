#!/usr/bin/env python3
"""Create the save-safe WP1287 video-state/logging isolation stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1286-pre-program-cache-freeze-isolation-save-safe"
NATIVE_ROOT = ROOT / "artifacts/diagnostics/wp1287-video-state-logging-nativepack-v1"
EBOOT = NATIVE_ROOT / "EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1287-video-state-logging-isolation-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1287-video-state-logging-isolation.xml"
BASE_MANIFEST_SHA256 = "27f034c0835382790a4b93e9aca1ebbd2c7ceaf64ae9f10659c7c39f481e3563"
BASE_EBOOT_SHA256 = "0c3411abffeb0625b17639486623ab015c316189691fb900c0b3ab16d6b79c67"
RAW_ELF_SHA256 = "e2ea083962e879d5147860660c4cd3164f6434c2574f6dc723da7821c8e1ce02"
EBOOT_SHA256 = "2b9b382016354573686bb9212605f3fb8be6e527b169f11aafb02ab50e17e0d7"
SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
FRAME_PACKED_SENTINEL = Path("USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
TIMING_SENTINEL = Path("USRDIR/openmw/wp1211-world-phase-timing.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1287 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1286 isolation base drifted")
    if stage_wp939.sha256_file(BASE_ROOT / "stage/USRDIR/EBOOT.BIN") != BASE_EBOOT_SHA256:
        raise ValueError("WP1286 WP1214 EBOOT drifted")
    if stage_wp939.sha256_file(NATIVE_ROOT / "openmw-wp1287-v1-raw.elf") != RAW_ELF_SHA256:
        raise ValueError("WP1287 patched raw ELF drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1287 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    eboot = stage / "USRDIR/EBOOT.BIN"
    shutil.copy2(EBOOT, eboot)
    settings = stage / SETTINGS
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(settings) != SETTINGS_SHA256:
        raise ValueError("production settings drifted")
    if stage_wp939.sha256_file(layout) != LAYOUT_SHA256:
        raise ValueError("display-settings layout drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("retained frame-packed request sentinel is missing")
    if not (stage / SBS_SENTINEL).is_file():
        raise ValueError("retained SBS request sentinel is missing")
    if (stage / TIMING_SENTINEL).exists():
        raise ValueError("timing sentinel must not enter the hardware package")

    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1287 Video-State Log Isolation",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1287 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1287 hardware update contains game or mod content")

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
            "work_package": "WP-1287-VIDEO-STATE-LOGGING-ISOLATION",
            "source_work_package": "WP-1214-SOFTWARE-CURSOR-GEOMETRY-REUSE",
            "title": "OpenMW PS3 WP1287 Video-State Log Isolation",
            "version": "02.33",
            "raw_elf_sha256": RAW_ELF_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": eboot.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "isolation_baseline": "exact WP1214 code/layout with equal-length persistent-state and trace-path substitutions",
            "code_bytes_changed": False,
            "executable_layout_changed": False,
            "fresh_control_profile_slot": "OPENMWPS3-W1287",
            "forced_initial_display_profile": "720p60_mono",
            "automatic_display_profile": "720p60_mono",
            "frame_packed_3d_default": False,
            "frame_packed_hardware_request": False,
            "side_by_side_1080p_request": False,
            "retained_video_sentinels_ignored": True,
            "existing_control_profile_preserved": True,
            "wp1287_unique_durable_logs": True,
            "durable_engine_constructor_trace": "/dev_hdd0/tmp/openmw_ps3_w1287_engine_constructor_trace.txt",
            "durable_engine_entry_trace": "/dev_hdd0/tmp/openmw_ps3_wp1287_installed_runtime_root.txt",
            "durable_rsx_initialization_trace": "/dev_hdd0/tmp/openmw_ps3_w1287_rsx_init_trace.txt",
            "durable_sdl_initialization_trace": "/dev_hdd0/tmp/openmw_ps3_w1287_sdl_initialization_trace.txt",
            "durable_video_confirmation_trace": "/dev_hdd0/tmp/openmw_ps3_w1287_video_confirmation_trace.txt",
            "durable_video_transition_trace": "/dev_hdd0/tmp/openmw_ps3_w1287_video_transition_trace.txt",
            "program_front_cache_included": False,
            "rsx_software_cursor_included": False,
            "ps3_display_settings_ui": True,
            "frame_packed_request_retained_in_payload": True,
            "side_by_side_request_retained_in_payload": True,
            "stereo_ui_mrt": True,
            "stereo_depth_scaler": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_runtime_stability": "pending_wp1287_hardware_check",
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
