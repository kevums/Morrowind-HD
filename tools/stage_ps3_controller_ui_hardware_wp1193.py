#!/usr/bin/env python3
"""Create the save-safe WP1193 PlayStation-controller UI update stage."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import stage_physical_video_handoff_wp939 as stage_wp939


ROOT = Path(__file__).resolve().parents[1]
BASE_ROOT = ROOT / "artifacts/diagnostics/wp1192-shared-water-frames-hardware-save-safe"
EBOOT = ROOT / "artifacts/diagnostics/wp1193-ps3-controller-ui-nativepack-v2/EBOOT.BIN"
OUTPUT_ROOT = ROOT / "artifacts/diagnostics/wp1193-ps3-controller-ui-hardware-save-safe-v2"
PARAM_XML = ROOT / "config/param-openmw-wp1193-ps3-controller-ui.xml"
BASE_MANIFEST_SHA256 = "3e35ab2b06eebefa76cbd867f0c96a3ceb74e0ec738ecab78de08fa67f548014"
BASE_LAYOUT_SHA256 = "10f02b89bc3d0037fe3611eaf8e9ee9dfdb530a6aa2e5b2a05db0cd6c32a7411"
EBOOT_SHA256 = "5a127413ad140dbceec5bf2f11a6a1b90fcc4ef21fce85f08af6777a1dd67b82"
SENTINEL = Path("USRDIR/openmw/wp1193-ps3-controller-ui.enabled")
LAYOUT = Path("USRDIR/openmw/resources/vfs/mygui/openmw_controllerbuttons.layout")
PS3_LAYOUT_REPLACEMENTS = {
    "textures\\omw_steam_button_dpad.dds": "textures\\omw_psx_button_dpad.dds",
    "textures\\omw_steam_button_a.dds": "textures\\omw_psx_button_x.dds",
    "textures\\omw_steam_button_b.dds": "textures\\omw_psx_button_circle.dds",
    "textures\\omw_steam_button_x.dds": "textures\\omw_psx_button_square.dds",
    "textures\\omw_steam_button_y.dds": "textures\\omw_psx_button_triangle.dds",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    host_tools = args.host_tools.resolve(strict=True)
    output_root = args.output_root.resolve()
    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() or building.exists():
        raise FileExistsError(f"refusing to replace WP1193 stage: {output_root}")
    if stage_wp939.sha256_file(BASE_ROOT / "PAYLOAD-SHA256SUMS") != BASE_MANIFEST_SHA256:
        raise ValueError("WP1192 base drifted")
    if stage_wp939.sha256_file(EBOOT) != EBOOT_SHA256:
        raise ValueError("WP1193 EBOOT drifted")

    shutil.copytree(BASE_ROOT, building, copy_function=shutil.copy2)
    stage = building / "stage"
    shutil.copy2(EBOOT, stage / "USRDIR/EBOOT.BIN")
    layout = stage / LAYOUT
    if stage_wp939.sha256_file(layout) != BASE_LAYOUT_SHA256:
        raise ValueError("WP1192 controller-button layout drifted")
    layout_text = layout.read_text(encoding="utf-8")
    for xbox_path, ps3_path in PS3_LAYOUT_REPLACEMENTS.items():
        if layout_text.count(xbox_path) != 1:
            raise ValueError(f"expected one controller layout path: {xbox_path}")
        layout_text = layout_text.replace(xbox_path, ps3_path)
    if any(path in layout_text for path in PS3_LAYOUT_REPLACEMENTS):
        raise ValueError("Xbox-style face or D-pad fallback remains in controller layout")
    layout.write_text(layout_text, encoding="utf-8", newline="\n")
    (stage / SENTINEL).write_text(
        "WP1193 presents PS3 glyphs and names without changing gameplay bindings.\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(
        [
            sys.executable,
            str(host_tools / "sfo.py"),
            "--title",
            "OpenMW PS3 WP1193 PS3 UI",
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
            "work_package": "WP-1193-PS3-CONTROLLER-UI-HARDWARE",
            "source_work_package": "WP-1193-PS3-CONTROLLER-UI",
            "title": "OpenMW PS3 WP1193 PS3 UI",
            "version": "02.07",
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": EBOOT.stat().st_size,
            "controller_layout_sha256": stage_wp939.sha256_file(layout),
            "payload_manifest_sha256": stage_wp939.sha256_file(manifest),
            "stage_files": len(entries),
            "face_glyphs": ["cross", "circle", "square", "triangle"],
            "binding_names": [
                "Cross", "Circle", "Square", "Triangle", "Select", "Start",
                "L1", "R1", "L2", "R2", "L3", "R3",
            ],
            "playstation_layout_fallback": True,
            "bindings_unchanged": True,
            "native_menu_action_trace": True,
            "ps3_controller_presentation_required": True,
            "parked_wp1183_included": False,
            "physical_ps3_evidence": False,
            "hardware_test_requested": False,
            "rpcs3_evidence": "reports/runtime/wp1193-ps3-controller-ui-rpcs3-0004",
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
