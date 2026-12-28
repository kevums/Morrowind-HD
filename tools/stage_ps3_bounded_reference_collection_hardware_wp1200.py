#!/usr/bin/env python3
"""Create the save-safe WP1200 bounded reference-collection hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1199-bounded-nearest-selection-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1200-bounded-reference-collection-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1200-bounded-reference-collection-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1200-bounded-reference-collection.xml"
BASE_MANIFEST_SHA256 = "a111ca51eaab952b36de2161bb587737e41c74600f3bc694543a6b654d170b3f"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "b2c5a5e4beffdad64e53a2fc8572ace445d1bf60c42fa7e0f84c03993b7568ec"
SENTINEL = Path("USRDIR/openmw/wp1200-bounded-reference-collection.enabled")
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
        raise FileExistsError(f"refusing to replace WP1200 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1199 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1200 bounded reference-collection EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1199 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1200 resolves distant references per cell and bounds the global nearest set.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1200 Ref Paging",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1200 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1200 hardware update contains game or mod content")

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
            "work_package": "WP-1200-BOUNDED-REFERENCE-COLLECTION-HARDWARE",
            "source_work_package": "WP-1200-BOUNDED-REFERENCE-COLLECTION-CANDIDATE",
            "title": "OpenMW PS3 WP1200 Ref Paging",
            "version": "02.13",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "reference_collection_method": "per_cell_bounded_max_heap",
            "reference_collection_scope": "distant_chunks",
            "reference_collection_global_map_materialized": False,
            "reference_collection_coverage_reduced": False,
            "active_grid_collection_unchanged": True,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1200-performance-reference-collection-rpcs3-0001",
                "balanced": "reports/runtime/wp1200-balanced-reference-collection-rpcs3-0001",
                "quality": "reports/runtime/wp1200-quality-reference-collection-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 22650880,
                "balanced": 20029440,
                "quality": 13082624,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 140,
            },
            "rpcs3_reference_collection_markers": {
                "performance": 0,
                "balanced": 8,
                "quality": 13,
            },
            "rpcs3_maximum_collected_refs": {
                "performance": 0,
                "balanced": 420,
                "quality": 1821,
            },
            "rpcs3_maximum_peak_cell_entries": {
                "performance": 0,
                "balanced": 159,
                "quality": 214,
            },
            "rpcs3_maximum_collection_capacity": {
                "performance": 0,
                "balanced": 48,
                "quality": 48,
            },
            "rpcs3_full_map_entries_avoided": {
                "performance": 0,
                "balanced": 524,
                "quality": 3633,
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
