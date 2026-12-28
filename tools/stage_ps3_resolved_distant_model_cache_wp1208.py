#!/usr/bin/env python3
"""Create the save-safe WP1208 resolved-model-cache frame-packed stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1207-cached-distant-reference-distance-hardware-save-safe"
)
EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp1208-resolved-distant-model-cache-nativepack-v1/EBOOT.BIN"
)
OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1208-resolved-distant-model-cache-hardware-save-safe"
)
PARAM_XML = ROOT / "config/param-openmw-wp1208-model-cache.xml"
BASE_MANIFEST_SHA256 = "0bac4638f25143ea6a9c14da7deaab655f933a413141059c56d8413236dafe54"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "7f0f1469ee2f436c29da473d4cfd39f7f8cb68b6228f485f8186ac80122f37fb"
FRAME_PACKED_SENTINEL = Path(
    "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled"
)
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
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
        raise FileExistsError(f"refusing to replace WP1208 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1207 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1208 resolved-model-cache EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1207 production settings drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1207 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1208 Model Cache",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1208 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(
        path.suffix.casefold() in blocked
        for path in stage.rglob("*")
        if path.is_file()
    ):
        raise AssertionError("WP1208 hardware update contains game or mod content")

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
            "work_package": "WP-1208-RESOLVED-DISTANT-MODEL-CACHE",
            "source_work_package": "WP-1207-CACHED-DISTANT-REFERENCE-DISTANCE",
            "title": "OpenMW PS3 WP1208 Model Cache",
            "version": "02.21",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "automatic_display_profile": "720p_frame_packed_30",
            "frame_packed_hardware_request": True,
            "frame_packed_display_profile": 2,
            "frame_packed_surface": [1280, 1470],
            "frame_packed_eye_surface": [1280, 720],
            "frame_packed_target_pairs_per_second": 30,
            "frame_packed_default_depth_scale": 1.0,
            "frame_packed_fixed_ui_zero_disparity": True,
            "stereo_ui_deferred_after_world_eyes": True,
            "cached_distant_reference_distance": True,
            "resolved_distant_model_cache": True,
            "resolved_model_cache_key": "worldspace_refid_content_file_lod",
            "resolved_model_cache_negative_entries": True,
            "resolved_model_cache_candidate_set_unchanged": True,
            "rpcs3_resolved_model_cache_evidence": (
                "reports/runtime/wp1208-resolved-distant-model-cache-rpcs3-0001"
            ),
            "rpcs3_resolved_model_cache_requests": 238,
            "rpcs3_resolved_model_cache_hits": 185,
            "rpcs3_resolved_model_cache_misses": 53,
            "rpcs3_resolved_model_cache_hit_rate": 0.7773109243697479,
            "rpcs3_resolved_model_cache_entries": 53,
            "rpcs3_candidate_coverage_unchanged": True,
            "rpcs3_left_world_draws": 6,
            "rpcs3_right_world_draws": 6,
            "rpcs3_left_ui_draws": 2618,
            "rpcs3_right_ui_draws": 2618,
            "rpcs3_fixed_ui_overlap_fraction": 0.9992965177629265,
            "rpcs3_stereo_image_gate_passed": True,
            "rpcs3_paged_instances": 108,
            "rpcs3_minimum_available_bytes": 18915328,
            "rpcs3_distant_terrain_enabled": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "wp1206_physical_frame_packed_functional_pass": True,
            "wp1206_physical_performance_acceptable": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_hardware_result": "pending_wp1208_loading_comparison",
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
