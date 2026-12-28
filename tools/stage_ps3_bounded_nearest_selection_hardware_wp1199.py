#!/usr/bin/env python3
"""Create the save-safe WP1199 bounded nearest-selection hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1198-visible-water-cadence-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1199-bounded-nearest-selection-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1199-bounded-nearest-selection-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1199-bounded-nearest-selection.xml"
BASE_MANIFEST_SHA256 = "2e95e106ee4bbdf3d67325431d7f00dbce3ee6fd35cef1170860a39f86b090d2"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "8e14ce5179e638bf0d2b54e4cb01e4d229e0248a10d81ef9f43f6f22f3f44357"
SENTINEL = Path("USRDIR/openmw/wp1199-bounded-nearest-selection.enabled")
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
        raise FileExistsError(f"refusing to replace WP1199 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1198 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1199 bounded nearest-selection EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1198 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1199 bounds exact nearest-object ranking workspace to each chunk budget.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1199 Nearest Paging",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1199 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1199 hardware update contains game or mod content")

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
            "work_package": "WP-1199-BOUNDED-NEAREST-SELECTION-HARDWARE",
            "source_work_package": "WP-1199-BOUNDED-NEAREST-SELECTION-CANDIDATE",
            "title": "OpenMW PS3 WP1199 Nearest Paging",
            "version": "02.12",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "nearest_selection_method": "bounded_max_heap",
            "nearest_selection_workspace": "candidate_budget",
            "nearest_selection_complexity": "n_log_k",
            "nearest_selection_coverage_reduced": False,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1199-performance-nearest-selection-rpcs3-0001",
                "balanced": "reports/runtime/wp1199-balanced-nearest-selection-rpcs3-0001",
                "quality": "reports/runtime/wp1199-quality-nearest-selection-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 22126592,
                "balanced": 20029440,
                "quality": 13082624,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 140,
            },
            "rpcs3_nearest_selection_markers": {
                "performance": 0,
                "balanced": 8,
                "quality": 13,
            },
            "rpcs3_maximum_collected_refs": {
                "performance": 0,
                "balanced": 420,
                "quality": 1821,
            },
            "rpcs3_maximum_selection_workspace_capacity": {
                "performance": 0,
                "balanced": 48,
                "quality": 48,
            },
            "rpcs3_selection_workspace_bytes_avoided": {
                "performance": 0,
                "balanced": 13992,
                "quality": 58536,
            },
            "rpcs3_quality_memory_gain_vs_wp1198_bytes": 393216,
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
