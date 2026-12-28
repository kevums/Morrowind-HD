#!/usr/bin/env python3
"""Create the save-safe WP1192 shared-water-frame update stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1191-distant-object-quality-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1192-shared-water-frames-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1192-shared-water-frames-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1192-shared-water-frames.xml"
BASE_MANIFEST_SHA256 = "a8878525d9e39604cf3e590686b34bd67cec08110774cb6f0586693dc52e2ab8"
EBOOT_SHA256 = "947a7287632597bb85ecbac0da7280032fc44375b3f4452cee7efa3cc64cde5d"
SENTINEL = Path("USRDIR/openmw/wp1192-shared-water-frames.enabled")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1192 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1191 base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1192 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    (stage / SENTINEL).write_text(
        "WP1192 shares immutable world and local-map water frame objects.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1192 SHARED WATER",
            "--appid",
            "OMWP00010",
            "-f",
            str(PARAM_XML),
            str(stage / "PARAM.SFO"),
        ],
        check=True,
    )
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
            "work_package": "WP-1192-SHARED-WATER-FRAMES-HARDWARE",
            "source_work_package": "WP-1192-SHARED-WATER-FRAMES",
            "title": "OpenMW PS3 WP1192 SHARED WATER",
            "version": "02.06",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "shared_water_frame_count": 32,
            "shared_world_local_water_texture_objects": True,
            "separate_world_local_water_states": True,
            "separate_world_local_water_controllers": True,
            "rpcs3_evidence": "reports/runtime/wp1192-shared-water-frames-rpcs3-0003",
            "exterior_continuity_evidence": "reports/runtime/wp1191-distant-object-quality-rpcs3-0007",
            "existing_save_files_preserved": True,
            "bethesda_game_data_included": False,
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
