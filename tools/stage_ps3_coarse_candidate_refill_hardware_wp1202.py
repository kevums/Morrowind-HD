#!/usr/bin/env python3
"""Create the save-safe WP1202 coarse candidate refill hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1201-nearest-first-realization-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1202-coarse-candidate-refill-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1202-coarse-candidate-refill-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1202-coarse-candidate-refill.xml"
BASE_MANIFEST_SHA256 = "2bde46a33346a162bf9179f65911ee4aaa39e523417773744cb2a7e1b0c4ad04"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "77704533f3f35cc91f51a9d03415eaf4337bb3e667f19f8bd91be4a1b42aead1"
SENTINEL = Path("USRDIR/openmw/wp1202-coarse-candidate-refill.enabled")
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
        raise FileExistsError(f"refusing to replace WP1202 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1201 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1202 coarse-refill EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1201 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1202 refills coarse distant-object candidates within fixed realization budgets.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1202 Far Refill",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1202 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1202 hardware update contains game or mod content")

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
            "work_package": "WP-1202-COARSE-CANDIDATE-REFILL-HARDWARE",
            "source_work_package": "WP-1202-COARSE-CANDIDATE-REFILL-CANDIDATE",
            "title": "OpenMW PS3 WP1202 Far Refill",
            "version": "02.15",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "candidate_refill_scope": "coarse_chunks_only",
            "previous_coarse_candidate_pool": 8,
            "coarse_candidate_pool": 32,
            "coarse_instance_budget": 2,
            "coarse_template_budget": 4,
            "coarse_vertex_budget": 8192,
            "candidate_refill_coverage_reduced": False,
            "active_grid_candidate_pool_unchanged": True,
            "candidate_set_unchanged": False,
            "wp1201_realization_candidate_set_unchanged": True,
            "object_paging_budgets": {
                "cell1": [48, 16, 10, 32768],
                "cell2": [32, 8, 8, 16384],
                "coarse": [32, 2, 4, 8192],
            },
            "quality_coarse_chunks_restored": 2,
            "quality_coarse_instances_restored": 4,
            "quality_coarse_candidates_examined": 37,
            "quality_coarse_radius_rejects": 33,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1202-performance-coarse-refill-rpcs3-0001",
                "balanced": "reports/runtime/wp1202-balanced-coarse-refill-rpcs3-0001",
                "quality": "reports/runtime/wp1202-quality-coarse-refill-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 23961600,
                "balanced": 20291584,
                "quality": 13213696,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 144,
            },
            "rpcs3_selected_candidates": {
                "performance": 0,
                "balanced": 352,
                "quality": 528,
            },
            "rpcs3_examined_candidates": {
                "performance": 0,
                "balanced": 238,
                "quality": 350,
            },
            "rpcs3_unvisited_candidates": {
                "performance": 0,
                "balanced": 114,
                "quality": 178,
            },
            "rpcs3_early_exit_chunks": {
                "performance": 0,
                "balanced": 7,
                "quality": 12,
            },
            "rpcs3_full_map_entries_avoided": {
                "performance": 0,
                "balanced": 524,
                "quality": 3585,
            },
            "rpcs3_selection_workspace_bytes_avoided": {
                "performance": 0,
                "balanced": 13992,
                "quality": 57960,
            },
            "rpcs3_minimum_available_bytes": 13213696,
            "rpcs3_total_object_instances_accepted": 144,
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
    result.pop("rpcs3_quality_memory_gain_vs_wp1198_bytes", None)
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
