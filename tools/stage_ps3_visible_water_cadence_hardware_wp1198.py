#!/usr/bin/env python3
"""Create the save-safe WP1198 visible-water cadence hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1197-adaptive-object-paging-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1198-visible-water-cadence-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1198-visible-water-cadence-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1198-visible-water-cadence.xml"
BASE_MANIFEST_SHA256 = "09b7c95d882a8d20432fcb50178685e6f4272939ab8228c01f99bef1a7b6e231"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "a311a99923eedd081ed875a0fdaa66067be3a6605bf1c879b31fd7aace96e590"
SENTINEL = Path("USRDIR/openmw/wp1198-visible-water-cadence.enabled")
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
        raise FileExistsError(f"refusing to replace WP1198 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1197 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1198 visible-water cadence EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1197 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1198 connects graphics presets to visible simple-water animation cadence.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1198 Water Cadence",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1198 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1198 hardware update contains game or mod content")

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
            "work_package": "WP-1198-VISIBLE-WATER-CADENCE-HARDWARE",
            "source_work_package": "WP-1198-VISIBLE-WATER-CADENCE-CANDIDATE",
            "title": "OpenMW PS3 WP1198 Water Cadence",
            "version": "02.11",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "visible_water_cadence_enabled": True,
            "visible_water_absolute_time": True,
            "visible_water_texture_apply_every_traversal": True,
            "visible_water_sample_divisors": {
                "performance": 4,
                "balanced": 2,
                "quality": 1,
            },
            "visible_water_samples_per_32_traversals": {
                "performance": 8,
                "balanced": 16,
                "quality": 32,
            },
            "water_reflection_enabled": False,
            "water_refraction_enabled": False,
            "water_ripple_render_target_enabled": False,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1198-performance-visible-water-rpcs3-0001",
                "balanced": "reports/runtime/wp1198-balanced-visible-water-rpcs3-0001",
                "quality": "reports/runtime/wp1198-quality-visible-water-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 23961600,
                "balanced": 18980864,
                "quality": 12689408,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 140,
            },
            "rpcs3_preset_terrain_view_distance": {
                "performance": 9459.307,
                "balanced": 14188.96,
                "quality": 18918.613,
            },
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
