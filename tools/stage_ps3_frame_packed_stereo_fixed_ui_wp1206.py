#!/usr/bin/env python3
"""Create the save-safe WP1206 frame-packed stereo fixed-UI stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1205-frame-packed-stereo-rendering-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1206-stereo-fixed-ui-nativepack-v4/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1206-frame-packed-stereo-fixed-ui-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1206-frame-packed-stereo-fixed-ui.xml"
BASE_MANIFEST_SHA256 = "e7e6d767b6a574933d81dfe5151f12a245cf2a75420556e9533c5286e4f65d93"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "a13b9ff9f3d458cb26198c46a3dcc3de172910f783913469a7071393b8daef13"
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
        raise FileExistsError(f"refusing to replace WP1206 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1205 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1206 stereo fixed-UI EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1205 production settings drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1205 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1206 Stereo HUD",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1206 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(
        path.suffix.casefold() in blocked
        for path in stage.rglob("*")
        if path.is_file()
    ):
        raise AssertionError("WP1206 hardware update contains game or mod content")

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
            "work_package": "WP-1206-FRAME-PACKED-STEREO-FIXED-UI",
            "source_work_package": "WP-1206-STEREO-FIXED-UI-CANDIDATE",
            "title": "OpenMW PS3 WP1206 Stereo HUD",
            "version": "02.19",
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
            "stereo_eye_tag_route": True,
            "stereo_half_eye_separation": True,
            "stereo_ui_deferred_after_world_eyes": True,
            "stereo_ui_geometry_residents": 128,
            "stereo_ui_queue_capacity": 256,
            "sbs_diagnostic_sentinel_included": False,
            "rpcs3_stereo_fixed_ui_evidence": (
                "reports/runtime/wp1206-stereo-fixed-ui-rpcs3-0004"
            ),
            "rpcs3_stereo_surface": [1920, 1080],
            "rpcs3_stereo_eye_surface": [960, 1080],
            "rpcs3_left_eye_unique_colors": 2414,
            "rpcs3_right_eye_unique_colors": 2428,
            "rpcs3_left_world_draws": 6,
            "rpcs3_right_world_draws": 6,
            "rpcs3_left_ui_draws": 2702,
            "rpcs3_right_ui_draws": 2702,
            "rpcs3_ui_packets_deferred": 2702,
            "rpcs3_ui_packets_flushed": 2702,
            "rpcs3_ui_queue_overflows": 0,
            "rpcs3_left_fixed_ui_candidate_pixels": 2847,
            "rpcs3_right_fixed_ui_candidate_pixels": 2843,
            "rpcs3_matching_fixed_ui_candidate_pixels": 2841,
            "rpcs3_fixed_ui_overlap_fraction": 0.9992965177629265,
            "rpcs3_fixed_ui_correspondence_passed": True,
            "rpcs3_eye_difference_fraction": 0.9538233024691358,
            "rpcs3_stereo_image_gate_passed": True,
            "rpcs3_paged_instances": 108,
            "rpcs3_minimum_available_bytes": 17604608,
            "rpcs3_ps3_controller_ui_observed": True,
            "rpcs3_water_drift_observed": True,
            "rpcs3_distant_terrain_enabled": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "physical_ps3_evidence": False,
            "physical_frame_packed_evidence": False,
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
