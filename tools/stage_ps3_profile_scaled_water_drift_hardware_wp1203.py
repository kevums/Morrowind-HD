#!/usr/bin/env python3
"""Create the save-safe WP1203 profile-scaled water-drift hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1202-coarse-candidate-refill-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1203-profile-scaled-water-drift-nativepack-v2/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1203-profile-scaled-water-drift-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1203-profile-scaled-water-drift.xml"
BASE_MANIFEST_SHA256 = "6a9ddb8a45418fd55dd9e3d4b3da5129c50e3d4c8c7aabb156289247cf1ea063"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "d8016b0c193022b423d688e2530fde033b816ba81cfff3f9f49f552459ee01e3"
SENTINEL = Path("USRDIR/openmw/wp1203-profile-scaled-water-drift.enabled")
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
        raise FileExistsError(f"refusing to replace WP1203 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1202 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1203 water-drift EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1202 production settings drifted")
    (stage / SENTINEL).write_text(
        "WP1203 profile-scaled absolute-time water UV drift on the native PS3 world path.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1203 Water Drift",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1203 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1203 hardware update contains game or mod content")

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
            "work_package": "WP-1203-PROFILE-SCALED-WATER-DRIFT-HARDWARE",
            "source_work_package": "WP-1203-PROFILE-SCALED-WATER-DRIFT-CANDIDATE",
            "title": "OpenMW PS3 WP1203 Water Drift",
            "version": "02.16",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "water_uv_drift_source": "absolute_time",
            "water_uv_drift_u_speed": 3.0 / 256.0,
            "water_uv_drift_v_speed": 2.0 / 256.0,
            "water_uv_drift_profile_divisors": {
                "performance": 4,
                "balanced": 2,
                "quality": 1,
            },
            "water_uv_drift_samples_per_32_traversals": {
                "performance": 8,
                "balanced": 16,
                "quality": 32,
            },
            "water_uv_matrix_applies_per_32_traversals": 32,
            "water_uv_native_packet_observed_all_presets": True,
            "water_uv_extra_textures": 0,
            "water_uv_extra_geometry": 0,
            "water_uv_extra_draws": 0,
            "water_uv_rtt_targets": 0,
            "rpcs3_preset_evidence": {
                "performance": "reports/runtime/wp1203-performance-water-drift-rpcs3-0001",
                "balanced": "reports/runtime/wp1203-balanced-water-drift-rpcs3-0001",
                "quality": "reports/runtime/wp1203-quality-water-drift-rpcs3-0001",
            },
            "rpcs3_preset_minimum_available_bytes": {
                "performance": 24879104,
                "balanced": 20291584,
                "quality": 13213696,
            },
            "rpcs3_preset_paged_instances": {
                "performance": 0,
                "balanced": 108,
                "quality": 144,
            },
            "rpcs3_minimum_available_bytes": 13213696,
            "rpcs3_total_object_instances_accepted": 144,
            "rpcs3_memory_floor_bytes": 12582912,
            "rpcs3_all_presets_passed": True,
            "rpcs3_land_water_baseline_preserved": True,
            "distant_terrain_and_object_coverage_preserved": True,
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
