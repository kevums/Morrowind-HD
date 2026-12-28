#!/usr/bin/env python3
"""Create the save-safe WP1279 cumulative load-optimization hardware stage."""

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
PRODUCTION_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1277-direct-sysfs-shared-read-production-rpcs3-v1"
)
EBOOT = PRODUCTION_ROOT / "stage/USRDIR/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1279-cumulative-load-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1279-cumulative-load-hardware.xml"
BASE_MANIFEST_SHA256 = "39a65fc47b3b29d1d77a52347c4224db129263f0bba7ed66c07f266003914d25"
PRODUCTION_MANIFEST_SHA256 = "87095b1f582fb3fc01dd10c4ab51eeb3ec72467a7186b1a26289241ff94e3c56"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
BASE_LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
EBOOT_SHA256 = "798651f54104c1b2df687f3c186aa67a7da18c81409e33b819d4f58f8ee63871"
RAW_ELF_SHA256 = "2dce40667b08a94bcc265f5eacb85f848bcf397cc67bab228dd0609698d9102d"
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
        raise FileExistsError(f"refusing to replace WP1279 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1251 hardware baseline drifted")
    if (
        stage_wp939.sha256_file(PRODUCTION_ROOT / "PAYLOAD-SHA256SUMS")
        != PRODUCTION_MANIFEST_SHA256
    ):
        raise ValueError("WP1277 production validation stage drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1277 diagnostics-stripped production EBOOT drifted")
    production_result = json.loads(
        (PRODUCTION_ROOT / "result.json").read_text(encoding="utf-8")
    )
    required_production = {
        "work_package": "WP-1277-DIRECT-SYSFS-SHARED-READ-PRODUCTION-CANDIDATE",
        "diagnostics_stripped": True,
        "direct_sysfs_shared_read": True,
        "shared_bsa_seek_backend": "sysFsLseek",
        "shared_bsa_read_backend": "sysFsRead",
        "candidate_set_changed": False,
        "visual_policy_changed": False,
        "physical_ps3_evidence": False,
    }
    for key, expected in required_production.items():
        if production_result.get(key) != expected:
            raise ValueError(f"WP1277 production contract drifted: {key}")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1251 production settings drifted")
    if stage_wp939.sha256_file(layout) != BASE_LAYOUT_SHA256:
        raise ValueError("WP1251 display-settings layout drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1251 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    if (stage / TIMING_SENTINEL).exists():
        raise ValueError("timing sentinel must not enter the hardware package")

    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1279 Load Checkpoint",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1279 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1279 hardware update contains game or mod content")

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
            "work_package": "WP-1279-CUMULATIVE-LOAD-HARDWARE",
            "source_work_package": "WP-1277-DIRECT-SYSFS-SHARED-READ-PRODUCTION-CANDIDATE",
            "title": "OpenMW PS3 WP1279 Load Checkpoint",
            "version": "02.29",
            "raw_elf_sha256": RAW_ELF_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "wp1248_black_screen_console_freeze": True,
            "wp1251_cursor_visible_user_confirmed": True,
            "wp1251_freeze_isolation_checkpoint_cleared": True,
            "production_baseline": "WP1277 diagnostics-stripped cumulative renderer-load candidate",
            "accepted_cumulative_load_changes": [
                "shared constrained BSA DDS and NIF readers",
                "direct small-NIF prebuffer hash",
                "fused NIF little-endian reads",
                "16 KiB small-DDS stream buffer",
                "unbuffered shared BSA stdio",
                "fused DDS payload and header reads",
                "direct PSL1GHT sysFs shared reads",
            ],
            "diagnostics_stripped": True,
            "ps3_software_cursor_enabled": True,
            "ps3_software_cursor_renderer": "rsx_fixed_ui",
            "ps3_display_settings_ui": True,
            "frame_packed_3d_default": True,
            "stereo_ui_mrt": True,
            "stereo_depth_scaler": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_runtime_stability_and_load_performance": "pending_wp1279_hardware_check",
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
