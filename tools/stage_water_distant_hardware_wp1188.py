#!/usr/bin/env python3
"""Create the owner-safe WP1188 water+distant hardware update stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1184-current-renderer-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1188-compact-water-grid-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1188-water-distant-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1188-water-distant-hardware.xml"
BASE_MANIFEST_SHA256 = "61ff61038bd1ce457ed694d6af5668d2d837e98a2ac5043d828d1c88b9eccca9"
EBOOT_SHA256 = "a4013814d04481ad172dff6b50fa1fa78cdbfc205d3959d7f1c10fb60d4d81fa"
SENTINEL = Path("USRDIR/openmw/wp1118-distant-structure-tier.enabled")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1188 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1184 save-safe base manifest drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1188 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    (stage / SENTINEL).write_text(
        "WP1188 bounded WP1120 distant-natural hardware comparison.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1188 WATER + DISTANT",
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
        "".join(f"{digest}  ./{relative.as_posix()}\n" for digest, relative in entries),
        encoding="utf-8",
        newline="\n",
    )
    result_path = building / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result.update(
        {
            "work_package": "WP-1188-WATER-DISTANT-HARDWARE",
            "source_work_package": "WP-1188-COMPACT-WATER-GRID",
            "title": "OpenMW PS3 WP1188 WATER + DISTANT",
            "version": "02.03",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "compact_water_grid_enabled": True,
            "water_source_vertices": 6400,
            "water_compact_vertices": 1681,
            "water_indices": 9600,
            "water_attribute_bytes_before": 204800,
            "water_attribute_bytes_after": 53792,
            "distant_natural_control_enabled": True,
            "distant_activation_radius": 4096,
            "distant_retirement_radius": 4608,
            "distant_resident_target": 152,
            "distant_memory_floor_bytes": 12582912,
            "rpcs3_exact_runtime_and_config_evidence": "reports/runtime/wp1188-compact-water-grid-rpcs3-0005",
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
