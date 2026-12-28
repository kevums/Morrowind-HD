#!/usr/bin/env python3
"""Create the save-safe WP1201 nearest-first realization hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1200-bounded-reference-collection-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1201-nearest-first-realization-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1201-nearest-first-realization-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1201-nearest-first-realization.xml"
BASE_MANIFEST_SHA256 = "a5c57908b6eaa6ed7616740b9e1d339106a90b3086f69214366e7e7a3c334015"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "9deb95226fe9c0622a10ea60678cf3ae2901dd35401ebf3c7b2fb660116aac49"
SENTINEL = Path("USRDIR/openmw/wp1201-nearest-first-realization.enabled")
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
        raise FileExistsError(f"refusing to replace WP1201 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1200 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1201 nearest-first EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1200 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1201 realizes bounded distant candidates nearest-first and exits saturated chunks early.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1201 Near Paging",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1201 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1201 hardware update contains game or mod content")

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
            "work_package": "WP-1201-NEAREST-FIRST-REALIZATION-HARDWARE",
            "source_work_package": "WP-1201-NEAREST-FIRST-REALIZATION-CANDIDATE",
            "title": "OpenMW PS3 WP1201 Near Paging",
            "version": "02.14",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "realization_order": "distance_then_refnum",
            "realization_storage": "contiguous",
            "candidate_set_unchanged": True,
            "map_nodes_released_before_templates": True,
            "instance_budget_early_exit_enabled": True,
            "active_grid_realization_unchanged": True,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1201-performance-nearest-first-rpcs3-0001",
                "balanced": "reports/runtime/wp1201-balanced-nearest-first-rpcs3-0001",
                "quality": "reports/runtime/wp1201-quality-nearest-first-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 23830528,
                "balanced": 19767296,
                "quality": 13213696,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 140,
            },
            "rpcs3_selected_candidates": {
                "performance": 0,
                "balanced": 352,
                "quality": 480,
            },
            "rpcs3_examined_candidates": {
                "performance": 0,
                "balanced": 238,
                "quality": 329,
            },
            "rpcs3_unvisited_candidates": {
                "performance": 0,
                "balanced": 114,
                "quality": 151,
            },
            "rpcs3_early_exit_chunks": {
                "performance": 0,
                "balanced": 7,
                "quality": 10,
            },
            "rpcs3_memory_floor_bytes": 12582912,
            "rpcs3_all_presets_passed": True,
            "rpcs3_land_water_baseline_preserved": True,
            "visible_water_cadence_preserved": True,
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
