#!/usr/bin/env python3
"""Create the save-safe WP1214 cursor and geometry-reuse hardware stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1212-resource-front-cache-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1214-software-cursor-nativepack-v1/EBOOT.BIN"
EVIDENCE = ROOT / "reports/runtime/wp1214-software-cursor-rpcs3-0001/result.json"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1214-software-cursor-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1214-software-cursor.xml"
BASE_MANIFEST_SHA256 = "740fbf1b3ea064c4558b36cc7ad65736c916d42e01afc1734a8038ad9d73739c"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
BASE_LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
EBOOT_SHA256 = "0c3411abffeb0625b17639486623ab015c316189691fb900c0b3ab16d6b79c67"
EVIDENCE_SHA256 = "5c16abaff791222cc7da717618ffbc2a10bf89d894e40ba280cd555ca6405a5c"
FRAME_PACKED_SENTINEL = Path("USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
TIMING_SENTINEL = Path("USRDIR/openmw/wp1211-world-phase-timing.enabled")
SETTINGS = Path("USRDIR/config/openmw/settings.cfg")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1214 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1212 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1214 cursor/geometry EBOOT drifted")
    if stage_wp939.sha256_file(EVIDENCE) != EVIDENCE_SHA256:
        raise ValueError("WP1214 RPCS3 evidence drifted")
    evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    if not evidence.get("geometry_description_bypass_gate_passed") or not evidence.get("passed"):
        raise ValueError("WP1214 RPCS3 geometry-bypass gate did not pass")
    if evidence.get("software_cursor_enable_markers") != 1:
        raise ValueError("WP1214 software cursor initialization drifted")
    if evidence.get("geometry_describe_bypasses") != evidence.get("geometry_front_hits"):
        raise ValueError("WP1214 resident-hit bypass accounting drifted")
    if evidence.get("paged_object_instances_observed") != 108:
        raise ValueError("WP1214 distant-object coverage drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1212 production settings drifted")
    if stage_wp939.sha256_file(layout) != BASE_LAYOUT_SHA256:
        raise ValueError("WP1212 display-settings layout drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1212 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    if (stage / TIMING_SENTINEL).exists():
        raise ValueError("timing sentinel must not enter the hardware package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1214 Cursor + Geometry",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1214 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1214 hardware update contains game or mod content")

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
            "work_package": "WP-1214-SOFTWARE-CURSOR-GEOMETRY-REUSE",
            "source_work_package": "WP-1212-RESOURCE-FRONT-CACHE",
            "title": "OpenMW PS3 WP1214 Cursor + Geometry",
            "version": "02.25",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "ps3_software_cursor_enabled": True,
            "ps3_hardware_cursor_disabled": True,
            "software_cursor_visibility_tracks_window_manager": True,
            "rpcs3_software_cursor_enable_markers": evidence[
                "software_cursor_enable_markers"
            ],
            "geometry_description_bypass": True,
            "rpcs3_geometry_front_hits": evidence["geometry_front_hits"],
            "rpcs3_geometry_describe_bypasses": evidence[
                "geometry_describe_bypasses"
            ],
            "rpcs3_left_geometry_describe_bypasses": evidence[
                "left_geometry_describe_bypasses"
            ],
            "rpcs3_right_geometry_describe_bypasses": evidence[
                "right_geometry_describe_bypasses"
            ],
            "rpcs3_paged_instances": evidence["paged_object_instances_observed"],
            "rpcs3_minimum_available_bytes": evidence["minimum_available_bytes"],
            "rpcs3_geometry_description_bypass_gate_passed": True,
            "world_phase_timing_enabled": False,
            "world_phase_timing_flush_overhead_excluded": True,
            "rpcs3_evidence": "reports/runtime/wp1214-software-cursor-rpcs3-0001",
            "ps3_display_settings_ui": True,
            "frame_packed_3d_default": True,
            "stereo_ui_mrt": True,
            "stereo_ui_submission_reduction_fraction": 0.5,
            "cached_distant_reference_distance": True,
            "resolved_distant_model_cache": True,
            "existing_save_files_preserved": True,
            "fixture_save_excluded_from_update": True,
            "bethesda_game_data_included": False,
            "wp1206_physical_frame_packed_functional_pass": True,
            "physical_ps3_evidence": False,
            "hardware_test_requested": True,
            "physical_cursor_visibility": "pending_wp1214_hardware_check",
            "physical_frame_rate_and_loading": "pending_wp1214_hardware_comparison",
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
