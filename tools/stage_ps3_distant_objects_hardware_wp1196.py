#!/usr/bin/env python3
"""Create the save-safe WP1196 bounded distant-object hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1195-distant-terrain-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1196-bounded-object-paging-nativepack-v2/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1196-distant-objects-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1196-distant-objects.xml"
BASE_MANIFEST_SHA256 = "6a62202ec763168a38a1770f401880916191261ea770592bb48ee2d71802ad65"
BASE_SETTINGS_SHA256 = "88e6a3fe61e3d8abb7c7f4060e0877d2c37177fb300ab195cc76988232c9e4a7"
EBOOT_SHA256 = "29451258397cb08e18214af34aab9ae1df14bd81f98f91f58fe19079835ee8d2"
SENTINEL = Path("USRDIR/openmw/wp1196-ps3-distant-objects.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
BASE_TERRAIN_BLOCK = """[Terrain]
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
DISTANT_OBJECT_BLOCK = """[Terrain]
distant terrain = true
lod factor = 0.5
vertex lod mod = -1
composite map level = 8
composite map resolution = 128
max composite geometry size = 8.0
debug chunks = false
object paging = true
object paging active grid = false
object paging merge factor = 250
object paging min size = 0.02
object paging min size merge factor = 1.0
object paging min size cost multiplier = 25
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
        raise FileExistsError(f"refusing to replace WP1196 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1195 distant-terrain hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1196 bounded distant-object EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1195 production settings drifted")
    settings_text = settings.read_text(encoding="utf-8")
    if settings_text.count("viewing distance = 12288") != 1:
        raise ValueError("expected exactly one WP1195 viewing-distance value")
    if settings_text.count(BASE_TERRAIN_BLOCK) != 1:
        raise ValueError("expected exactly one WP1195 terrain control block")
    settings_text = settings_text.replace("viewing distance = 12288", "viewing distance = 16384")
    settings_text = settings_text.replace(BASE_TERRAIN_BLOCK, DISTANT_OBJECT_BLOCK)
    settings.write_text(settings_text, encoding="utf-8", newline="\n")
    (stage / SENTINEL).write_text(
        "WP1196 enables memory-bounded distant-object paging over WP1195 terrain.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1196 Distant Objects",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1196 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1196 hardware update contains game or mod content")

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
            "work_package": "WP-1196-PS3-DISTANT-OBJECTS-HARDWARE",
            "source_work_package": "WP-1196-PS3-DISTANT-OBJECTS-CANDIDATE",
            "title": "OpenMW PS3 WP1196 Distant Objects",
            "version": "02.09",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "distant_terrain_enabled": True,
            "bounded_quadtree_minimum_chunk_cells": 1.0,
            "object_paging_enabled": True,
            "object_paging_active_grid_enabled": False,
            "base_viewing_distance": 16384,
            "preset_viewing_distances": {
                "performance": 8192,
                "balanced": 12288,
                "quality": 16384,
            },
            "lod_factor": 0.5,
            "vertex_lod_mod": -1,
            "composite_maps_enabled": False,
            "object_paging_merge_factor": 250,
            "object_paging_min_size": 0.02,
            "object_paging_min_size_merge_factor": 1.0,
            "object_paging_min_size_cost_multiplier": 25,
            "maximum_candidate_refs_per_chunk": 256,
            "maximum_instances_per_chunk": 64,
            "maximum_templates_per_chunk": 32,
            "maximum_vertex_instances_per_chunk": 131072,
            "water_culling_enabled": True,
            "rpcs3_evidence": "reports/runtime/wp1196-ps3-distant-objects-rpcs3-0002",
            "rpcs3_land_visually_confirmed": True,
            "rpcs3_water_visually_confirmed": True,
            "rpcs3_distant_objects_visually_confirmed": True,
            "rpcs3_water_land_order_visually_confirmed": True,
            "rpcs3_object_chunks": 8,
            "rpcs3_total_object_instances_accepted": 389,
            "rpcs3_minimum_available_bytes": 13344768,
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
