#!/usr/bin/env python3
"""Create the save-safe WP1291 clean main-menu hardware-test stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1287-video-state-logging-isolation-save-safe"
NATIVE_ROOT = ROOT / "artifacts/diagnostics/wp1291-main-menu-log-isolation-nativepack-v1"
EBOOT = NATIVE_ROOT / "EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1291-main-menu-log-isolation-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1291-main-menu-log-isolation.xml"
BASE_MANIFEST_SHA256 = "3ad9ffce7db0cec14c96fc1d2660b6214d415ba6235902e26e068e6d3241787d"
BASE_EBOOT_SHA256 = "2b9b382016354573686bb9212605f3fb8be6e527b169f11aafb02ab50e17e0d7"
LINKED_ELF_SHA256 = "2e220064a392748ea2f80ec305c1324a98be275e8db3592cc4d468f23d9ff703"
EBOOT_SHA256 = "ddd2b17b416a74a1ef47ac7db05db430e20e05589e8f957ef72cfd4456f573d6"
SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
CONFIG = Path("USRDIR/openmw/openmw.cfg")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")
PASSIVE_SENTINEL = Path("USRDIR/openmw/wp1291-main-menu-log-isolation.enabled")
CHARGEN_ROUTE_SENTINELS = tuple(
    Path(f"USRDIR/openmw/{name}")
    for name in (
        "wp1054-canonical-name-commit.enabled",
        "wp1055-canonical-race-traversal.enabled",
        "wp1059-canonical-race-selection.enabled",
        "wp1061-canonical-class-choice.enabled",
        "wp1181-canonical-chargen-completion.enabled",
        "wp1182-post-chargen-visible-ui.enabled",
    )
)
STEREO_REQUEST_SENTINELS = tuple(
    Path(f"USRDIR/openmw/{name}")
    for name in (
        "wp1204-frame-packed-hardware-request.enabled",
        "wp1205-1080p-side-by-side-request.enabled",
    )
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
        raise FileExistsError(f"refusing to replace WP1291 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1287 tested stage drifted")
    if stage_wp939.sha256_file(BASE_ROOT / "stage/USRDIR/EBOOT.BIN") != BASE_EBOOT_SHA256:
        raise ValueError("WP1287 tested EBOOT drifted")
    if stage_wp939.sha256_file(NATIVE_ROOT / "openmw-wp1291-linked.elf") != LINKED_ELF_SHA256:
        raise ValueError("WP1291 linked ELF drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1291 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    config = stage / CONFIG
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(settings) != SETTINGS_SHA256:
        raise ValueError("production settings drifted")
    if stage_wp939.sha256_file(layout) != LAYOUT_SHA256:
        raise ValueError("display-settings layout drifted")

    for relative in CHARGEN_ROUTE_SENTINELS + STEREO_REQUEST_SENTINELS:
        path = stage / relative
        if not path.is_file():
            raise ValueError(f"expected WP1287 isolation input is missing: {relative}")
        path.unlink()
    passive = stage / PASSIVE_SENTINEL
    if passive.exists():
        raise ValueError("WP1291 passive sentinel already exists in base")
    passive.write_text(
        "work-package=WP-1291\nmode=main-menu-log-isolation\nautomatic-world-route=false\n",
        encoding="ascii",
        newline="\n",
    )

    config_lines = config.read_text(encoding="utf-8").splitlines()
    if "skip-menu=false" not in config_lines:
        raise ValueError("WP1291 must use the OpenMW main menu")
    if any(line == "new-game=true" or line.startswith("start=") for line in config_lines):
        raise ValueError("WP1291 config contains an automatic world-entry directive")
    if any((stage / path).exists() for path in CHARGEN_ROUTE_SENTINELS):
        raise AssertionError("chargen automation survived WP1291 cleanup")
    if any((stage / path).exists() for path in STEREO_REQUEST_SENTINELS):
        raise AssertionError("stereo request survived WP1291 cleanup")

    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1291 Main-Menu Log Isolation",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1291 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1291 hardware update contains game or mod content")

    entries = stage_wp939.manifest_for(stage)
    manifest = building / "PAYLOAD-SHA256SUMS"
    manifest.write_text(
        "".join(f"{digest}  ./{path.as_posix()}\n" for digest, path in entries),
        encoding="utf-8",
        newline="\n",
    )
    result_path = building / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result.pop("raw_elf_sha256", None)
    result.update(
        {
            "work_package": "WP-1291-MAIN-MENU-LOG-ISOLATION",
            "source_work_package": "WP-1287-VIDEO-STATE-LOGGING-ISOLATION",
            "title": "OpenMW PS3 WP1291 Main-Menu Log Isolation",
            "version": "02.34",
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": (stage / "USRDIR/EBOOT.BIN").stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "isolation_baseline": "exact tested WP1287 linked image with equal-length persistent-state and trace-path substitutions",
            "code_bytes_changed": False,
            "executable_layout_changed": False,
            "fresh_control_profile_slot": "OPENMWPS3-W1291",
            "forced_initial_display_profile": "720p60_mono",
            "automatic_display_profile": "720p60_mono",
            "frame_packed_3d_default": False,
            "frame_packed_hardware_request": False,
            "side_by_side_1080p_request": False,
            "frame_packed_request_retained_in_payload": False,
            "side_by_side_request_retained_in_payload": False,
            "frame_packed_request_retained": False,
            "retained_video_sentinels_ignored": False,
            "pre_game_automation_compiled": True,
            "pre_game_handoff_mode": "single_player",
            "openmw_main_menu_authoritative": True,
            "openmw_skip_menu": False,
            "openmw_new_game_automatic": False,
            "automatic_world_route": False,
            "expected_first_openmw_state": "main_menu",
            "expected_scene": "OpenMW main menu",
            "canonical_route_sentinel_count": 0,
            "chargen_route_sentinels_removed": [path.as_posix() for path in CHARGEN_ROUTE_SENTINELS],
            "stereo_request_sentinels_removed": [path.as_posix() for path in STEREO_REQUEST_SENTINELS],
            "passive_package_sentinel": PASSIVE_SENTINEL.as_posix(),
            "wp1291_unique_durable_logs": True,
            "durable_engine_constructor_trace": "/dev_hdd0/tmp/openmw_ps3_w1291_engine_constructor_trace.txt",
            "durable_engine_entry_trace": "/dev_hdd0/tmp/openmw_ps3_wp1291_installed_runtime_root.txt",
            "durable_rsx_initialization_trace": "/dev_hdd0/tmp/openmw_ps3_w1291_rsx_init_trace.txt",
            "durable_sdl_initialization_trace": "/dev_hdd0/tmp/openmw_ps3_w1291_sdl_initialization_trace.txt",
            "durable_video_confirmation_trace": "/dev_hdd0/tmp/openmw_ps3_w1291_video_confirmation_trace.txt",
            "durable_video_transition_trace": "/dev_hdd0/tmp/openmw_ps3_w1291_video_transition_trace.txt",
            "program_front_cache_included": False,
            "rsx_software_cursor_included": False,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_runtime_stability": "pending_wp1291_hardware_check",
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
