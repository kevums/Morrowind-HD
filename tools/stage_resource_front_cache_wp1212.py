#!/usr/bin/env python3
"""Create the save-safe WP1212 constant-time resource-cache stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1210-stereo-ui-mrt-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1212-resource-front-cache-nativepack-v1/EBOOT.BIN"
EVIDENCE = ROOT / "reports/runtime/wp1212-resource-front-cache-rpcs3-0001/result.json"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1212-resource-front-cache-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1212-resource-front-cache.xml"
BASE_MANIFEST_SHA256 = "afd76fb9e7802f52b285360a84d7acdeb19d0868975ad527532e65f8a72c8394"
BASE_SETTINGS_SHA256 = "c523e77ace28e6efc06da3dda85680e79fb95570449c14e43f1b9ea65132dc84"
BASE_LAYOUT_SHA256 = "8a10317543259992d399a02ef01677f1c35a1c92d9f4f396ee83f99041fa3c17"
EBOOT_SHA256 = "14713be247c6eafbef4759d3e6b93feaccbb95914d69bb52cbee39d59cbc9e01"
EVIDENCE_SHA256 = "67b1521a5ad06df913e0014244dbb62dcf96b4368cf4ca8b28f256e034f526c1"
FRAME_PACKED_SENTINEL = Path("USRDIR/openmw/wp1204-frame-packed-hardware-request.enabled")
SBS_SENTINEL = Path("USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled")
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
        raise FileExistsError(f"refusing to replace WP1212 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1210 hardware base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1212 resource-cache EBOOT drifted")
    if stage_wp939.sha256_file(EVIDENCE) != EVIDENCE_SHA256:
        raise ValueError("WP1212 RPCS3 evidence drifted")
    evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    if not evidence.get("resource_front_cache_gate_passed") or not evidence.get("passed"):
        raise ValueError("WP1212 RPCS3 front-cache gate did not pass")
    if evidence.get("paged_object_instances_observed") != 108:
        raise ValueError("WP1212 distant-object coverage drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    settings = stage / SETTINGS
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(settings) != BASE_SETTINGS_SHA256:
        raise ValueError("WP1210 production settings drifted")
    if stage_wp939.sha256_file(layout) != BASE_LAYOUT_SHA256:
        raise ValueError("WP1210 display-settings layout drifted")
    if not (stage / FRAME_PACKED_SENTINEL).is_file():
        raise ValueError("WP1210 frame-packed request sentinel is missing")
    if (stage / SBS_SENTINEL).exists():
        raise ValueError("SBS diagnostic sentinel must not enter frame-packed package")
    if (stage / "USRDIR/openmw/wp1211-world-phase-timing.enabled").exists():
        raise ValueError("WP1211 timing sentinel must not enter the hardware package")
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1212 Resource Cache",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
    if list(stage.rglob("*.omwsave")):
        raise AssertionError("WP1212 hardware update must not bundle a save fixture")
    blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    if any(path.suffix.casefold() in blocked for path in stage.rglob("*") if path.is_file()):
        raise AssertionError("WP1212 hardware update contains game or mod content")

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
            "work_package": "WP-1212-RESOURCE-FRONT-CACHE",
            "source_work_package": "WP-1210-STEREO-UI-MRT",
            "title": "OpenMW PS3 WP1212 Resource Cache",
            "version": "02.24",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "layout_sha256": stage_wp939.sha256_file(layout),
            "settings_sha256": stage_wp939.sha256_file(settings),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "geometry_front_slots": 8192,
            "texture_front_slots": 4096,
            "front_cache_strong_validation": True,
            "front_cache_authoritative_fallback": True,
            "world_phase_timing_enabled": False,
            "world_phase_timing_flush_overhead_excluded": True,
            "rpcs3_evidence": "reports/runtime/wp1212-resource-front-cache-rpcs3-0001",
            "rpcs3_geometry_front_lookups": evidence["geometry_front_lookups"],
            "rpcs3_geometry_front_hits": evidence["geometry_front_hits"],
            "rpcs3_geometry_front_hit_rate": evidence["geometry_front_hit_rate"],
            "rpcs3_texture_front_lookups": evidence["texture_front_lookups"],
            "rpcs3_texture_front_hits": evidence["texture_front_hits"],
            "rpcs3_texture_front_hit_rate": evidence["texture_front_hit_rate"],
            "rpcs3_left_world_draws": evidence["world_phase_left"]["draws"],
            "rpcs3_right_world_draws": evidence["world_phase_right"]["draws"],
            "rpcs3_paged_instances": evidence["paged_object_instances_observed"],
            "rpcs3_minimum_available_bytes": evidence["minimum_available_bytes"],
            "rpcs3_resource_front_cache_gate_passed": True,
            "ps3_display_settings_ui": True,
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
            "physical_hardware_result": "pending_wp1212_frame_rate_and_loading_comparison",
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
