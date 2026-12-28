#!/usr/bin/env python3
"""Verify the WP978 exact third terrain-blend layer gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp978-terrain-blend-third-layer-rpcs3-0001"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp977-terrain-blend-deep-census-rpcs3-0001/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp978-owned-goty-terrain-blend-third-layer-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp978-terrain-blend-third-layer-nativepack-v1/"
    "openmw-wp978-terrain-blend-third-layer-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "ce726548193712e037c0f9b561299b47f097058b2b6314b3c019b08c4132f147"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "1da506ef9d0613bd572a9707e55e07ef768fb346559a1dad6befc22c3d0c21a7"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "4f6218e76754528b2ffa6d892e4711fbf3c60f1bdd51f6f149d8e32435dccbd9"
)
EXPECTED_OVERLAY_SHA256 = (
    "74313445b5f22b51707acc403f9f1285c61ee56ffaeb833038005de24d8c4773"
)
EXPECTED_TTY_SHA256 = (
    "f9a19df43451724f70cf6933cd437474ad97b6547f45581a465dcd1c37570ba0"
)
EXPECTED_FRAME_SHA256 = (
    "d1f8bfcd4ed22a1b93ca9b5c598fd63d2f8a2c38e4315389a06a05601537bb54"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "a5029b93a3b178b4c8d6c31acd3df620f1f7f88c8b31880c82eda3ce48065b07"
)
EXPECTED_TERRAIN_PROGRAM_SHA256 = (
    "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]


def marker(text: str, name: str) -> dict[str, str]:
    found: list[dict[str, str]] = []
    for line in text.splitlines():
        if line.startswith(name + " "):
            found.append(dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line)))
    return found[-1] if found else {}


def ppm_payload(data: bytes) -> bytes:
    header_end = data.find(b"\n255\n")
    if header_end < 0:
        raise ValueError("unsupported PPM header")
    return data[header_end + len(b"\n255\n") :]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--baseline-frame", type=Path, default=DEFAULT_BASELINE_FRAME)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_path = args.evidence / "TTY.log"
    frame_path = args.evidence / "guest-door-transition-frame.ppm"
    overlay_path = (
        ROOT
        / "overlays/openmw-0.51.0/"
        "wp978-ps3-terrain-blend-third-layer.patch"
    )
    tty_bytes = tty_path.read_bytes()
    frame_bytes = frame_path.read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    overlay_bytes = overlay_path.read_bytes()
    tty = tty_bytes.decode("utf-8", errors="replace")
    overlay = overlay_bytes.decode("utf-8", errors="strict")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    imports = inspect_linked_elf(args.linked_elf)
    config = marker(tty, "OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER_CONFIG")
    deep_config = marker(
        tty, "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_CENSUS_CONFIG"
    )
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    second_layer = marker(tty, "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER")
    third_layer = marker(tty, "OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER")

    current_pixels = ppm_payload(frame_bytes)
    baseline_pixels = ppm_payload(baseline_frame_bytes)
    channel_deltas = [
        abs(current - baseline)
        for current, baseline in zip(current_pixels, baseline_pixels)
    ]
    different_pixels = sum(
        current_pixels[offset : offset + 3]
        != baseline_pixels[offset : offset + 3]
        for offset in range(0, len(current_pixels), 3)
    )
    current_dark = [
        sum(current_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(current_pixels), 3)
    ]
    baseline_dark = [
        sum(baseline_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(baseline_pixels), 3)
    ]

    checks = {
        "third_layer_config_exact": config.get("schema") == "1"
        and config.get("enabled") == "1"
        and config.get("selected_layer") == "3"
        and config.get("ordinal_four_selected") == "0"
        and deep_config.get("enabled") == "0",
        "third_layer_marker_exact": third_layer.get("schema") == "1"
        and third_layer.get("selected_layer") == "3"
        and third_layer.get("ordinal_four_selected") == "0"
        and third_layer.get("leaves") == "33"
        and third_layer.get("bridge_rejected") == "0"
        and third_layer.get("emitted") == "33"
        and third_layer.get("program_rejected") == "0"
        and third_layer.get("resource_visited") == "33"
        and third_layer.get("resource_submitted") == "33"
        and third_layer.get("base_submitted") == "16"
        and third_layer.get("last_resource") == "0",
        "all_terrain_paths_exact": terrain.get("schema") == "1"
        and terrain.get("leaves") == "33"
        and terrain.get("bridge_rejected") == "0"
        and terrain.get("emitted") == "33"
        and terrain.get("program") == "terrain_blend"
        and terrain.get("program_sha") == EXPECTED_TERRAIN_PROGRAM_SHA256
        and terrain.get("resource_visited") == "33"
        and terrain.get("resource_submitted") == "33"
        and terrain.get("base_submitted") == "16"
        and terrain.get("last_resource") == "0"
        and second_layer.get("bridge_rejected") == "0"
        and second_layer.get("resource_submitted") == "33"
        and environment.get("terrain_base_leaves") == "16"
        and environment.get("terrain_base_rejected") == "0"
        and environment.get("terrain_base_emitted") == "16"
        and environment.get("terrain_base_resource_visited") == "16"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_leaves") == "33"
        and environment.get("terrain_blend_rejected") == "0"
        and environment.get("terrain_blend_emitted") == "33"
        and environment.get("terrain_blend_resource_visited") == "33"
        and environment.get("terrain_blend_submitted") == "33",
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "frame_valid": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and hashlib.sha256(frame_bytes).hexdigest() == EXPECTED_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels", 0) > 0,
        "frame_equivalence_exact": hashlib.sha256(
            baseline_frame_bytes
        ).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 3093
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-978"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 380
        and stage.get("terrain_blend_selected_layers") == [1, 2, 3]
        and bool(stage.get("terrain_blend_third_layer_selected"))
        and not bool(stage.get("terrain_blend_fourth_layer_selected"))
        and stage.get("terrain_blend_expected_leaves") == 33
        and stage.get("terrain_blend_expected_bridge_rejections") == 0
        and stage.get("terrain_blend_expected_program_rejections") == 0
        and stage.get("terrain_blend_expected_resource_submissions") == 33
        and stage.get("terrain_blend_expected_rsx_submissions") == 33
        and not bool(stage.get("terrain_blend_third_layer_release_default"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence"))
        and "wp977-terrain-blend-deep-census.enabled"
        not in stage.get("enabled_sentinels", []),
        "overlay_exact": hashlib.sha256(overlay_bytes).hexdigest()
        == EXPECTED_OVERLAY_SHA256
        and "ps3TerrainBlendThirdLayerDiagnostic" in overlay
        and "thirdBlendLayer" in overlay
        and "wp978-terrain-blend-third-layer.enabled" in overlay
        and "ordinal_four_selected=0" in overlay
        and "OpenMWPS3TerrainBlendContractEnvironment" in overlay,
        "evidence_hash_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-978",
        "passed": all(checks.values()),
        "checks": checks,
        "selected_blend_layer_ordinals": [1, 2, 3],
        "ordinal_four_selected": False,
        "terrain_base_submissions": 16,
        "terrain_blend_leaves": 33,
        "terrain_blend_bridge_rejections": 0,
        "terrain_blend_program_rejections": 0,
        "terrain_blend_submissions": 33,
        "frame_sha256": EXPECTED_FRAME_SHA256,
        "baseline_frame_sha256": EXPECTED_BASELINE_FRAME_SHA256,
        "frame_comparison": {
            "different_pixels": different_pixels,
            "max_channel_delta": max(channel_deltas),
            "dark_luma_threshold": 320,
            "baseline_dark_pixels": sum(baseline_dark),
            "current_dark_pixels": sum(current_dark),
            "dark_mask_changed_pixels": sum(
                current != baseline
                for current, baseline in zip(current_dark, baseline_dark)
            ),
        },
        "tty_sha256": EXPECTED_TTY_SHA256,
        "overlay_sha256": EXPECTED_OVERLAY_SHA256,
        "linked_elf_imports": imports,
        "next_gate": {
            "work_package": "WP-979",
            "scope": (
                "observe the retained ordinary perspective camera/transform "
                "and environment path now that all encountered terrain layers "
                "reach the finite native contract"
            ),
            "behavior_change": False,
            "terrain_submissions_preserved": 49,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "terrain-blend-third-layer-verification.json"
    )
    output.write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(verification, sort_keys=True))
    return 0 if verification["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
