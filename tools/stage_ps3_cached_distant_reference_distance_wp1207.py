#!/usr/bin/env python3
"""Create the save-safe WP1207 cached-distance frame-packed stage."""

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
    / "artifacts/diagnostics/wp1206-frame-packed-stereo-fixed-ui-hardware-save-safe"
)
EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp1207-cached-distant-reference-distance-nativepack-v1/EBOOT.BIN"
)
OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1207-cached-distant-reference-distance-hardware-save-safe"
)
PARAM_XML = ROOT / "config/param-openmw-wp1207-cached-distance.xml"
BASE_MANIFEST_SHA256 = "a969d65e84fe88330b330072dcf70b8f76442010717c2c8243cc14f75fb21c85"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "3ba51f9f99f668dd0d93b3865d34c67adc649ba445c3fc4bbe22ccfe345f8814"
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
        raise FileExistsError(f"refusing to replace WP1207 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1206 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1207 cached-distance EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1206 production settings drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1206 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1207 Distance Cache",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1207 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(
        path.suffix.casefold() in blocked
        for path in stage.rglob("*")
        if path.is_file()
    ):
        raise AssertionError("WP1207 hardware update contains game or mod content")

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
            "work_package": "WP-1207-CACHED-DISTANT-REFERENCE-DISTANCE",
            "source_work_package": "WP-1206-FRAME-PACKED-STEREO-FIXED-UI",
            "title": "OpenMW PS3 WP1207 Distance Cache",
            "version": "02.20",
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
            "frame_packed_blanking": {"y": 720, "height": 30},
            "frame_packed_target_pairs_per_second": 30,
            "frame_packed_default_depth_scale": 1.0,
            "frame_packed_fixed_ui_zero_disparity": True,
            "frame_packed_true_hdmi_mode_when_available": True,
            "frame_packed_unavailable_fallback": "720p_mono",
            "stereo_ui_deferred_after_world_eyes": True,
            "cached_distant_reference_distance": True,
            "cached_distance_scope": "distant_chunks_only",
            "cached_distance_candidate_set_unchanged": True,
            "rpcs3_cached_distance_evidence": (
                "reports/runtime/wp1207-cached-distant-reference-distance-rpcs3-0001"
            ),
            "rpcs3_cached_distance_markers": 8,
            "rpcs3_cached_distance_refs_collected": 1518,
            "rpcs3_cached_distance_evaluations": 1518,
            "rpcs3_cached_distance_one_per_collected_ref": True,
            "rpcs3_cached_distance_candidate_coverage_unchanged": True,
            "rpcs3_left_world_draws": 6,
            "rpcs3_right_world_draws": 6,
            "rpcs3_left_ui_draws": 2681,
            "rpcs3_right_ui_draws": 2681,
            "rpcs3_fixed_ui_overlap_fraction": 0.9992965177629265,
            "rpcs3_stereo_image_gate_passed": True,
            "rpcs3_paged_instances": 108,
            "rpcs3_minimum_available_bytes": 18653184,
            "rpcs3_distant_terrain_enabled": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "wp1206_physical_frame_packed_functional_pass": True,
            "wp1206_physical_performance_acceptable": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_hardware_result": "pending_wp1207_performance_comparison",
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
