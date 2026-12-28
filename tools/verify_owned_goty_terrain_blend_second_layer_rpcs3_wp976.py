#!/usr/bin/env python3
"""Verify the WP976 exact second terrain-blend layer gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp976-terrain-blend-second-layer-rpcs3-0001"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp975-terrain-blend-write-normals-rpcs3-0001/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp976-owned-goty-terrain-blend-second-layer-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp976-terrain-blend-second-layer-nativepack-v1/"
    "openmw-wp976-terrain-blend-second-layer-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "1ca9337d7d6254f666972ff6dcae6e209cdab30cc29e5e6a20a1ad569f656423"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "5a0af58b1a4b49cc91225cbc212eabd151a981a26c379de2235afdadcfc93270"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "2251850089ccbdf3fe56d7ea8e48e480392819630eb5985d5d8972b8176d8041"
)
EXPECTED_OVERLAY_SHA256 = (
    "56f0070e577b7bb9f73e228549a121820952aa48b8d2379269f33e719537687a"
)
EXPECTED_TTY_SHA256 = (
    "28aefe42fe9e14bd0ff041d722bbe55a80c719a7201590420e43a065c7be8c1d"
)
EXPECTED_FRAME_SHA256 = (
    "172f645ede67cc2dbb809ca3e6d9aba3332ab9e924bfb2cf45422d07cf66c59d"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "d3266f6d43ab4956a50857ade9f38d48d888f344a96c11d185b60c0f14ce86c5"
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
        "wp976-ps3-terrain-blend-second-layer.patch"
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
    config = marker(
        tty, "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER_CONFIG"
    )
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    second_layer = marker(
        tty, "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER"
    )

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
        "second_layer_config_exact": config.get("schema") == "1"
        and config.get("enabled") == "1"
        and config.get("selected_layer") == "2"
        and config.get("deeper_layers_fail_closed") == "1",
        "second_layer_marker_exact": second_layer.get("schema") == "1"
        and second_layer.get("selected_layer") == "2"
        and second_layer.get("deeper_layers_fail_closed") == "1"
        and second_layer.get("leaves") == "33"
        and second_layer.get("bridge_rejected") == "2"
        and second_layer.get("emitted") == "31"
        and second_layer.get("program_rejected") == "0"
        and second_layer.get("resource_visited") == "31"
        and second_layer.get("resource_submitted") == "31"
        and second_layer.get("base_submitted") == "16"
        and second_layer.get("last_resource") == "0",
        "accepted_terrain_paths_exact": terrain.get("schema") == "1"
        and terrain.get("leaves") == "33"
        and terrain.get("bridge_rejected") == "2"
        and terrain.get("emitted") == "31"
        and terrain.get("program") == "terrain_blend"
        and terrain.get("resource_visited") == "31"
        and terrain.get("resource_submitted") == "31"
        and terrain.get("base_submitted") == "16"
        and terrain.get("last_resource") == "0"
        and environment.get("terrain_base_leaves") == "16"
        and environment.get("terrain_base_rejected") == "0"
        and environment.get("terrain_base_emitted") == "16"
        and environment.get("terrain_base_resource_visited") == "16"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_leaves") == "33"
        and environment.get("terrain_blend_rejected") == "2"
        and environment.get("terrain_blend_emitted") == "31"
        and environment.get("terrain_blend_resource_visited") == "31"
        and environment.get("terrain_blend_submitted") == "31",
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
        "frame_change_exact": hashlib.sha256(baseline_frame_bytes).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 590244
        and max(channel_deltas) == 39
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-976"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("terrain_blend_selected_layers") == [1, 2]
        and bool(stage.get("terrain_blend_second_layer_selected"))
        and bool(stage.get("terrain_blend_deeper_layers_fail_closed"))
        and stage.get("terrain_blend_expected_leaves") == 33
        and stage.get("terrain_blend_expected_bridge_rejections") == 2
        and stage.get("terrain_blend_expected_program_rejections") == 0
        and stage.get("terrain_blend_expected_resource_submissions") == 31
        and stage.get("terrain_blend_expected_rsx_submissions") == 31
        and not bool(stage.get("terrain_blend_second_layer_release_default"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence")),
        "overlay_exact": hashlib.sha256(overlay_bytes).hexdigest()
        == EXPECTED_OVERLAY_SHA256
        and "ps3TerrainBlendSecondLayerDiagnostic" in overlay
        and "it == layers.begin() + 2" in overlay
        and "wp976-terrain-blend-second-layer.enabled" in overlay
        and "deeper_layers_fail_closed=1" in overlay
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
        "work_package": "WP-976",
        "passed": all(checks.values()),
        "checks": checks,
        "selected_blend_layer_ordinals": [1, 2],
        "deeper_layers_fail_closed": True,
        "terrain_base_submissions": 16,
        "terrain_blend_leaves": 33,
        "terrain_blend_bridge_rejections": 2,
        "terrain_blend_program_rejections": 0,
        "terrain_blend_submissions": 31,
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
            "work_package": "WP-977",
            "scope": (
                "census the exact layer ordinal, program hash, and semantic "
                "identity of the two remaining deeper terrain-blend draws"
            ),
            "behavior_change": False,
            "current_bridge_rejections_preserved": 2,
            "current_submissions_preserved": 31,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "terrain-blend-second-layer-verification.json"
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
