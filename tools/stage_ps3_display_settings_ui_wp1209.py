#!/usr/bin/env python3
"""Create the save-safe WP1209 PS3 display-settings frame-packed stage."""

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
    / "artifacts/diagnostics/wp1208-resolved-distant-model-cache-hardware-save-safe"
)
EBOOT = (
    ROOT
    / "artifacts/diagnostics/wp1209-ps3-display-settings-ui-nativepack-v1/EBOOT.BIN"
)
SOURCE_LAYOUT = Path(
    "/home/kevums/.cache/openmw-ps3/"
    "wp410-configure-through-icu-v2/source/files/data/mygui/"
    "openmw_settings_window.layout"
)
OUTPUT_ROOT = (
    ROOT
    / "artifacts/diagnostics/wp1209-ps3-display-settings-ui-hardware-save-safe"
)
PARAM_XML = ROOT / "config/param-openmw-wp1209-display-settings.xml"
BASE_MANIFEST_SHA256 = "fcedd8f2d58f427ca50a21db19dfc33d9886b45e869123b1cdc9633e0bb5c5b7"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
EBOOT_SHA256 = "ab9c18435a0c6888831a422c94a852d2fd26999c82486602df7780d4a89363d0"
LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
FRAME_PACKED_SENTINEL = Path(
    "USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled"
)
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--source-layout", type=Path, default=SOURCE_LAYOUT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    source_layout = args.source_layout.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1209 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1208 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1209 display-settings EBOOT drifted")
    if stage_wp939.sha256_file(source_layout) != LAYOUT_SHA256:
        raise ValueError("WP1209 Options layout drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    shutil.copy2(source_layout, stage / LAYOUT)
    settings = stage / SETTINGS
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1208 production settings drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1208 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1209 3D Settings",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1209 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(
        path.suffix.casefold() in blocked
        for path in stage.rglob("*")
        if path.is_file()
    ):
        raise AssertionError("WP1209 hardware update contains game or mod content")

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
            "work_package": "WP-1209-PS3-DISPLAY-SETTINGS-UI",
            "source_work_package": "WP-1208-RESOLVED-DISTANT-MODEL-CACHE",
            "title": "OpenMW PS3 WP1209 3D Settings",
            "version": "02.22",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(stage / LAYOUT),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "openmw_main_menu_authoritative": True,
            "legacy_blue_selector_presented": False,
            "ps3_display_settings_ui": True,
            "display_profile_choice_count": 5,
            "display_profiles": [
                "720p60",
                "1080p30",
                "frame-packed-720p30",
                "frame-sequential-720p30",
                "side-by-side-1080p30",
            ],
            "stereo_depth_minimum_step": 0,
            "stereo_depth_default_step": 10,
            "stereo_depth_maximum_step": 20,
            "stereo_depth_step_scale": 0.1,
            "settings_apply_after_restart": True,
            "saved_selection_precedes_legacy_request_sentinels": True,
            "automatic_display_profile": "720p_frame_packed_30_first_run_fallback",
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
            "rpcs3_display_settings_evidence": (
                "reports/runtime/wp1209-ps3-display-settings-ui-rpcs3-0002"
            ),
            "rpcs3_saved_display_profile": 4,
            "rpcs3_saved_stereo_depth_step": 10,
            "rpcs3_saved_selection_handoff_passed": True,
            "rpcs3_original_record_restored": True,
            "rpcs3_candidate_coverage_unchanged": True,
            "rpcs3_resolved_model_cache_hit_rate": 0.7773109243697479,
            "rpcs3_left_world_draws": 6,
            "rpcs3_right_world_draws": 6,
            "rpcs3_fixed_ui_overlap_fraction": 0.9992965177629265,
            "rpcs3_stereo_image_gate_passed": True,
            "rpcs3_paged_instances": 108,
            "rpcs3_minimum_available_bytes": 18128896,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "wp1206_physical_frame_packed_functional_pass": True,
            "wp1206_physical_performance_acceptable": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_hardware_result": "pending_wp1209_settings_and_performance_test",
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
