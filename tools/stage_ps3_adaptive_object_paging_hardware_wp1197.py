#!/usr/bin/env python3
"""Create the save-safe WP1197 adaptive object-paging hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1196-distant-objects-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1197-adaptive-object-paging-nativepack-v3/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1197-adaptive-object-paging-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1197-adaptive-object-paging.xml"
BASE_MANIFEST_SHA256 = "fc6bc5107a4bdd01538e54db46e39454145b9e212f1676a00f88686744d59b2f"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "1a319e265a23c9cd6063adb5103e12b18884af0031857209ee7404043160a6d5"
SENTINEL = Path("USRDIR/openmw/wp1197-adaptive-object-paging.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1197 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1196 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1197 adaptive object-paging EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1196 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1197 adapts object-paging budgets by quadtree chunk size.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1197 Adaptive Paging",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1197 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1197 hardware update contains game or mod content")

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
            "work_package": "WP-1197-ADAPTIVE-OBJECT-PAGING-HARDWARE",
            "source_work_package": "WP-1197-ADAPTIVE-OBJECT-PAGING-CANDIDATE",
            "title": "OpenMW PS3 WP1197 Adaptive Paging",
            "version": "02.10",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "adaptive_object_paging_enabled": True,
            "object_paging_budgets": {
                "cell1": [48, 16, 10, 32768],
                "cell2": [32, 8, 8, 16384],
                "coarse": [8, 2, 4, 8192],
            },
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1197-performance-adaptive-rpcs3-0002",
                "balanced": "reports/runtime/wp1197-balanced-adaptive-rpcs3-0002",
                "quality": "reports/runtime/wp1197-quality-adaptive-rpcs3-0003",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 23830528,
                "balanced": 20029440,
                "quality": 13082624,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 140,
            },
            "rpcs3_terrain_base_resources_submitted": 9,
            "rpcs3_memory_floor_bytes": 12582912,
            "rpcs3_all_presets_passed": True,
            "rpcs3_land_water_baseline_preserved": True,
            "ps3_controller_ui_baseline_preserved": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_hardware_result": "pending",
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
