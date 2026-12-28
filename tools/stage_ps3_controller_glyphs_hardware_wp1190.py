#!/usr/bin/env python3
"""Create the save-safe WP1190 PlayStation controller-glyph update stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1188-water-distant-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1190-ps3-controller-glyphs-nativepack-v1/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1190-ps3-controller-glyphs-hardware-save-safe"
PARAM_XML = ROOT / "config/param-openmw-wp1190-ps3-controller-glyphs.xml"
BASE_MANIFEST_SHA256 = "1337af538e4c3ea8619358eeb745076e21318598f6ddb8e02e784218219ccff1"
EBOOT_SHA256 = "75ffef12b8f0194bc24c0f856304b595b7197166bea51af2287456e48c4e149d"
SENTINEL = Path("USRDIR/openmw/wp1190-ps3-controller-glyphs.enabled")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1190 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1188 save-safe base manifest drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1190 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    (stage / SENTINEL).write_text(
        "WP1190 forces PlayStation glyph presentation on the PS3 build; bindings unchanged.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1190 PS3 BUTTON UI",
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
            "work_package": "WP-1190-PS3-CONTROLLER-GLYPHS-HARDWARE",
            "source_work_package": "WP-1190-PS3-CONTROLLER-GLYPHS",
            "title": "OpenMW PS3 WP1190 PS3 BUTTON UI",
            "version": "02.04",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "controller_menus_enabled": True,
            "ps3_controller_presentation": "playstation",
            "face_glyphs": ["cross", "circle", "square", "triangle"],
            "dpad_glyphs": "psx",
            "shoulder_glyphs": ["l1", "r1"],
            "trigger_glyphs": ["l2", "r2"],
            "bindings_unchanged": True,
            "rpcs3_exact_runtime_and_config_evidence":
                "reports/runtime/wp1190-ps3-controller-glyphs-rpcs3-0011",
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
