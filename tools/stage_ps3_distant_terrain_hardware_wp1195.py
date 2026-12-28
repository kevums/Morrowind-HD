#!/usr/bin/env python3
"""Create the save-safe WP1195 bounded distant-terrain hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1193-ps3-controller-ui-hardware-save-safe-v2"
EBOOT = ROOT / "artifacts/diagnostics/wp1195-bounded-distant-terrain-nativepack-v2/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1195-distant-terrain-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1195-distant-terrain.xml"
BASE_MANIFEST_SHA256 = "5ac98d059ae63a4a4098ae68a1e65d513f42881a21a973afe9b9b74377efcad5"
BASE_SETTINGS_SHA256 = "1cea6ad2c5d23ab3bdc52a4b2d401214d38b74cf0ad681f5900e55ee31f2d0eb"
EBOOT_SHA256 = "a0dc5a703af6a1c94f09af866a452484a83b73f1c3fabe60d4d01f210afffa10"
SENTINEL = Path("USRDIR/openmw/wp1195-ps3-distant-terrain.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
BASE_TERRAIN_BLOCK = """[Terrain]
distant terrain = false
object paging = false
object paging active grid = false"""
DISTANT_TERRAIN_BLOCK = """[Terrain]
distant terrain = true
lod factor = 0.5
vertex lod mod = -1
composite map level = 8
composite map resolution = 128
max composite geometry size = 8.0
debug chunks = false
object paging = false
object paging active grid = false
water culling = true"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1195 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1193 controller-UI hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1195 bounded distant-terrain EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1193 production settings drifted")
    settings_text = settings.read_text(encoding="utf-8")
    if settings_text.count("viewing distance = 4096") != 1:
        raise ValueError("expected exactly one WP1193 viewing-distance value")
    if settings_text.count(BASE_TERRAIN_BLOCK) != 1:
        raise ValueError("expected exactly one WP1193 terrain control block")
    settings_text = settings_text.replace("viewing distance = 4096", "viewing distance = 12288")
    settings_text = settings_text.replace(BASE_TERRAIN_BLOCK, DISTANT_TERRAIN_BLOCK)
    settings.write_text(settings_text, encoding="utf-8", newline="\n")
    (stage / SENTINEL).write_text(
        "WP1195 enables memory-bounded non-composite distant terrain; object paging remains off.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1195 Distant Terrain",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1195 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1195 hardware update contains game or mod content")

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
            "work_package": "WP-1195-PS3-DISTANT-TERRAIN-HARDWARE",
            "source_work_package": "WP-1195-PS3-DISTANT-TERRAIN-CANDIDATE",
            "title": "OpenMW PS3 WP1195 Distant Terrain",
            "version": "02.08",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "distant_terrain_enabled": True,
            "bounded_quadtree_minimum_chunk_cells": 1.0,
            "object_paging_enabled": False,
            "object_paging_active_grid_enabled": False,
            "base_viewing_distance": 12288,
            "preset_viewing_distances": {
                "performance": 6144,
                "balanced": 9216,
                "quality": 12288,
            },
            "lod_factor": 0.5,
            "vertex_lod_mod": -1,
            "composite_maps_enabled": False,
            "composite_map_threshold_cells": 256.0,
            "quadtree_root_size_cells_observed": 64.0,
            "water_culling_enabled": True,
            "rpcs3_evidence": "reports/runtime/wp1195-ps3-distant-terrain-rpcs3-0005",
            "rpcs3_land_visually_confirmed": True,
            "rpcs3_water_land_order_visually_confirmed": True,
            "rpcs3_minimum_available_bytes": 22650880,
            "rpcs3_terrain_base_resources_submitted": 9,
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
