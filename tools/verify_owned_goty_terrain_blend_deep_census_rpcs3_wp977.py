#!/usr/bin/env python3
"""Verify the WP977 remaining terrain-blend rejection census."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp977-terrain-blend-deep-census-rpcs3-0001"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp976-terrain-blend-second-layer-rpcs3-0001/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp977-owned-goty-terrain-blend-deep-census-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp977-terrain-blend-deep-census-nativepack-v1/"
    "openmw-wp977-terrain-blend-deep-census-linked.elf"
)
PROGRAM_SHA256 = (
    "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7"
)
EXPECTED_EBOOT_SHA256 = (
    "7460051a3e7eef4fad6edf3596334f1bec973f713ca45a7a6d96663f60551fb9"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "1e9ead233d0a76014167620c3d729f40d80baa527b661363b5f512d31f90919a"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "df3e1dae3fac2904f6b808366d488bf198076245831f0ec8a296e0718c74df57"
)
EXPECTED_OVERLAY_SHA256 = (
    "a9f899b8868fda4df7d43dc3c6b6e2a78c21c20dd4f5d50feb9e594c86beead1"
)
EXPECTED_TRACE_SHA256 = (
    "7d6a1bd27730b25b66d07de1c5fddfe6bd1a60d0ce030a43954287bed0f5b451"
)
EXPECTED_TTY_SHA256 = (
    "e5c867e59ea3272a4ce65721637d16eea6229020a1c7f0a9d4116fd412adf25e"
)
EXPECTED_FRAME_SHA256 = (
    "a5029b93a3b178b4c8d6c31acd3df620f1f7f88c8b31880c82eda3ce48065b07"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "172f645ede67cc2dbb809ca3e6d9aba3332ab9e924bfb2cf45422d07cf66c59d"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
REJECTION_MARKER = "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_REJECTION"


def records(text: str, name: str) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for line in text.splitlines():
        if line.startswith(name + " "):
            found.append(dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line)))
    return found


def marker(text: str, name: str) -> dict[str, str]:
    found = records(text, name)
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

    trace_path = args.evidence / "terrain-blend-deep-census.txt"
    tty_path = args.evidence / "TTY.log"
    frame_path = args.evidence / "guest-door-transition-frame.ppm"
    overlay_path = (
        ROOT
        / "overlays/openmw-0.51.0/"
        "wp977-ps3-terrain-blend-deep-census.patch"
    )
    trace_bytes = trace_path.read_bytes()
    tty_bytes = tty_path.read_bytes()
    frame_bytes = frame_path.read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    overlay_bytes = overlay_path.read_bytes()
    trace = trace_bytes.decode("utf-8", errors="strict")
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
    rejection_records = records(trace, REJECTION_MARKER)
    config = marker(
        tty, "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_CENSUS_CONFIG"
    )
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")
    census = marker(tty, "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_CENSUS")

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
    semantic_keys = {
        (
            record.get("layer_ordinal"),
            record.get("mesh"),
            record.get("texture0"),
            record.get("texture1"),
            record.get("program_sha256"),
        )
        for record in rejection_records
    }

    checks = {
        "deep_config_exact": config.get("schema") == "1"
        and config.get("enabled") == "1"
        and config.get("selected_layers") == "none"
        and config.get("expected_records") == "2"
        and config.get("submissions_unchanged") == "1",
        "two_unique_ordinal_three_records_exact": len(rejection_records) == 2
        and len(semantic_keys) == 2
        and [record.get("ordinal") for record in rejection_records] == ["1", "2"]
        and all(record.get("layer_ordinal") == "3" for record in rejection_records)
        and all(record.get("reason") == "blending_enabled" for record in rejection_records)
        and all(record.get("submitted") == "0" for record in rejection_records)
        and len({record.get("mesh") for record in rejection_records}) == 2
        and len({record.get("texture1") for record in rejection_records}) == 2,
        "deep_program_and_resources_exact": all(
            record.get("program_status") == "0"
            and record.get("program_sha256") == PROGRAM_SHA256
            and record.get("shader_count") == "4"
            and record.get("selected_id") == "7"
            and record.get("selected_name") == "terrain_blend"
            and record.get("active_units") == "0x3"
            and record.get("texture0_role") == "diffuse"
            and record.get("texture0_width") == "256"
            and record.get("texture0_height") == "256"
            and record.get("texture1_role") == "blend_map"
            and record.get("texture1_width") == "10"
            and record.get("texture1_height") == "10"
            for record in rejection_records
        ),
        "census_marker_exact": census.get("schema") == "1"
        and census.get("expected_records") == "2"
        and census.get("diagnostic_submissions") == "0"
        and census.get("leaves") == "33"
        and census.get("bridge_rejected") == "2"
        and census.get("emitted") == "31"
        and census.get("program_rejected") == "0"
        and census.get("resource_visited") == "31"
        and census.get("resource_submitted") == "31"
        and census.get("base_submitted") == "16"
        and census.get("last_resource") == "0",
        "accepted_terrain_paths_unchanged": terrain.get("leaves") == "33"
        and terrain.get("bridge_rejected") == "2"
        and terrain.get("emitted") == "31"
        and terrain.get("resource_visited") == "31"
        and terrain.get("resource_submitted") == "31"
        and terrain.get("base_submitted") == "16"
        and terrain.get("last_resource") == "0"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_rejected") == "2"
        and environment.get("terrain_blend_emitted") == "31"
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
        "frame_change_bounded": hashlib.sha256(baseline_frame_bytes).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 1854
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-977"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("terrain_blend_selected_layers") == [1, 2]
        and bool(stage.get("terrain_blend_deeper_layers_fail_closed"))
        and stage.get("terrain_blend_deep_census_expected_records") == 2
        and stage.get("terrain_blend_deep_census_diagnostic_submissions") == 0
        and stage.get("terrain_blend_expected_bridge_rejections") == 2
        and stage.get("terrain_blend_expected_program_rejections") == 0
        and stage.get("terrain_blend_expected_resource_submissions") == 31
        and not bool(stage.get("terrain_blend_deep_census_release_default"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence")),
        "overlay_exact": hashlib.sha256(overlay_bytes).hexdigest()
        == EXPECTED_OVERLAY_SHA256
        and "thirdBlendLayer" in overlay
        and "fourthBlendLayer" in overlay
        and "OpenMWPS3TerrainBlendEnvironmentLayer3" in overlay
        and "OpenMWPS3TerrainBlendEnvironmentLayer4" in overlay
        and "selected_layers=none" in overlay,
        "evidence_hashes_exact": hashlib.sha256(trace_bytes).hexdigest()
        == EXPECTED_TRACE_SHA256
        and hashlib.sha256(tty_bytes).hexdigest() == EXPECTED_TTY_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-977",
        "passed": all(checks.values()),
        "checks": checks,
        "deep_rejection_records": len(rejection_records),
        "deep_layer_ordinals": [
            int(record["layer_ordinal"]) for record in rejection_records
        ],
        "deep_program_sha256": PROGRAM_SHA256,
        "diagnostic_submissions": 0,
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
        "trace_sha256": EXPECTED_TRACE_SHA256,
        "tty_sha256": EXPECTED_TTY_SHA256,
        "overlay_sha256": EXPECTED_OVERLAY_SHA256,
        "linked_elf_imports": imports,
        "next_gate": {
            "work_package": "WP-978",
            "scope": "expose only terrain blend layer ordinal three",
            "expected_bridge_rejections": 0,
            "expected_emitted_and_submitted": 33,
            "ordinal_four_absent_on_route": True,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "terrain-blend-deep-census-verification.json"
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
