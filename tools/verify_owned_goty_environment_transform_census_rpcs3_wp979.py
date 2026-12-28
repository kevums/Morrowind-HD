#!/usr/bin/env python3
"""Verify the WP979 exact environment transform census."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp979-environment-transform-census-rpcs3-0003"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp978-terrain-blend-third-layer-rpcs3-0001/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp979-owned-goty-environment-transform-census-rpcs3-v3/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp979-environment-transform-census-nativepack-v3/"
    "openmw-wp979-environment-transform-census-linked.elf"
)
WP971_TRACE = (
    ROOT
    / "reports/runtime/wp971-ordinary-geometry-boundary-rpcs3-0006/"
    "guest-ordinary-geometry-boundary.txt"
)
EXPECTED_EBOOT_SHA256 = (
    "5dc2eb3c33e245e779eb8ccab5369f1dccabe408e78b9aceb58c8cde43fba22d"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "066510ac1431c78e04975bcb1097be09a4c1445ed29c4395ecf1f5b2995c2659"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "e1b91d1ed423124169cd900d41d39a43c4b13b44fa65b22b0828f2c19699267e"
)
EXPECTED_TTY_SHA256 = (
    "041cd2556fae0b3bbae3f1541d154b4b8d6b50d77b8cca4f3a6d695b547091fb"
)
EXPECTED_TRACE_SHA256 = (
    "ba875e8bd39a45f1bf5b7a591d3fb7b8502d2ddd149c8b4fe6c298fc1bb97fd1"
)
EXPECTED_FRAME_SHA256 = (
    "43a00ff1b1f40d3b246815becb83cddd5528840cd29b109ccfb8f0b93888df55"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "d1f8bfcd4ed22a1b93ca9b5c598fd63d2f8a2c38e4315389a06a05601537bb54"
)
ORTHOGRAPHIC_PROJECTION_1 = (
    "0x39800000,0x00000000,0x00000000,0x80000000,"
    "0x00000000,0x39800000,0x00000000,0x80000000,"
    "0x00000000,0x00000000,0xb7631a32,0xbf800238,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
ORTHOGRAPHIC_PROJECTION_2 = (
    "0x39800000,0x00000000,0x00000000,0x80000000,"
    "0x00000000,0x39800000,0x00000000,0x80000000,"
    "0x00000000,0x00000000,0xb7639a32,0xbf800239,"
    "0x00000000,0x00000000,0x00000000,0x3f800000"
)
PERSPECTIVE_PROJECTION = (
    "0x3fa646e1,0x00000000,0x00000000,0x00000000,"
    "0x00000000,0x3fddb3d7,0x00000000,0x00000000,"
    "0x00000000,0x00000000,0xbf802004,0xc0001002,"
    "0x00000000,0x00000000,0xbf800000,0x00000000"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]


def marker(text: str, name: str) -> dict[str, str]:
    found = [
        dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))
        for line in text.splitlines()
        if line.startswith(name + " ")
    ]
    return found[-1] if found else {}


def parse_records(text: str) -> list[dict[str, object]]:
    lines = text.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM ")
    ]
    records: list[dict[str, object]] = []
    for index in starts:
        header = dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", lines[index]))
        details: dict[str, str] = {}
        for line in lines[index + 1 : index + 15]:
            name, value = line.split("=", 1)
            details[name] = value
        records.append({"header": header, "details": details})
    return records


def parse_wp971_projections(text: str) -> list[str]:
    lines = text.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("OPENMW_PS3_WP971_ORDINARY_GEOMETRY ")
    ]
    return [lines[index + 2].split("=", 1)[1] for index in starts]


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

    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    trace_bytes = (args.evidence / "environment-transform-census.txt").read_bytes()
    frame_bytes = (args.evidence / "guest-door-transition-frame.ppm").read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    tty = tty_bytes.decode("utf-8", errors="replace")
    trace = trace_bytes.decode("utf-8", errors="strict")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    imports = inspect_linked_elf(args.linked_elf)
    records = parse_records(trace)
    headers = [record["header"] for record in records]
    details = [record["details"] for record in records]
    census = marker(tty, "OPENMW_PS3_WP979_ENVIRONMENT_TRANSFORM_CENSUS")
    environment = marker(tty, "OPENMW_PS3_WP967_ENVIRONMENT_CENSUS")
    terrain = marker(tty, "OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE")

    projection_groups = collections.Counter(
        (
            header["projection"],
            header["projection_hash"],
            header["route"],
        )
        for header in headers
    )
    expected_groups = collections.Counter(
        {
            ("orthographic", "5c6399efc93f3a5f", "terrain_base"): 16,
            ("orthographic", "5c6399efc93f3a5f", "terrain_blend"): 33,
            ("orthographic", "388baa1b0d4fbe3a", "terrain_base"): 16,
            ("orthographic", "388baa1b0d4fbe3a", "terrain_blend"): 33,
            ("perspective", "11a107ac15cb05cb", "terrain_base"): 6,
        }
    )
    wp971_projections = parse_wp971_projections(
        WP971_TRACE.read_text(encoding="utf-8")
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
        "census_marker_exact": census.get("schema") == "1"
        and census.get("expected_records") == "104"
        and census.get("record_limit") == "256"
        and census.get("diagnostic_submissions") == "0"
        and census.get("leaves") == "33"
        and census.get("bridge_rejected") == "0"
        and census.get("emitted") == "33"
        and census.get("program_rejected") == "0"
        and census.get("resource_visited") == "33"
        and census.get("resource_submitted") == "33"
        and census.get("base_submitted") == "16"
        and census.get("last_resource") == "0",
        "records_exact": len(records) == 104
        and [int(header["ordinal"]) for header in headers]
        == list(range(1, 105))
        and all(header.get("submitted") == "1" for header in headers)
        and all(len(record) == 14 for record in details),
        "projection_groups_exact": projection_groups == expected_groups
        and all(
            record["projection_matrix"] == ORTHOGRAPHIC_PROJECTION_1
            for record in details[:49]
        )
        and all(
            record["projection_matrix"] == ORTHOGRAPHIC_PROJECTION_2
            for record in details[49:98]
        )
        and all(
            record["projection_matrix"] == PERSPECTIVE_PROJECTION
            for record in details[98:]
        ),
        "cross_wp971_camera_identity_exact": wp971_projections[15]
        == PERSPECTIVE_PROJECTION
        and wp971_projections[22:].count(ORTHOGRAPHIC_PROJECTION_1) == 53
        and wp971_projections[22:].count(ORTHOGRAPHIC_PROJECTION_2) == 53,
        "transform_results_finite_and_exact": sum(
            int(header["referenced"]) for header in headers
        )
        == 159744
        and sum(int(header["finite"]) for header in headers) == 159744
        and sum(int(header["positive_w"]) for header in headers) == 158362
        and sum(int(header["negative_w"]) for header in headers) == 1382
        and sum(int(header["near_zero_w"]) for header in headers) == 0
        and sum(int(header["inside_clip"]) for header in headers) == 152548,
        "terrain_submission_preserved": environment.get("terrain_base_leaves")
        == "16"
        and environment.get("terrain_base_rejected") == "0"
        and environment.get("terrain_base_submitted") == "16"
        and environment.get("terrain_blend_leaves") == "33"
        and environment.get("terrain_blend_rejected") == "0"
        and environment.get("terrain_blend_submitted") == "33"
        and terrain.get("bridge_rejected") == "0"
        and terrain.get("resource_submitted") == "33"
        and terrain.get("last_resource") == "0",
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
        and different_pixels == 1317
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-979"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 381
        and stage.get("terrain_blend_selected_layers") == [1, 2, 3]
        and stage.get("environment_transform_census_expected_records") == 104
        and stage.get("environment_transform_census_record_limit") == 256
        and stage.get("environment_transform_census_diagnostic_submissions") == 0
        and not bool(stage.get("environment_transform_census_release_default"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence")),
        "evidence_hashes_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256
        and hashlib.sha256(trace_bytes).hexdigest() == EXPECTED_TRACE_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }
    verification = {
        "schema_version": 1,
        "work_package": "WP-979",
        "passed": all(checks.values()),
        "checks": checks,
        "records": len(records),
        "record_limit": 256,
        "projection_groups": [
            {
                "projection": projection,
                "projection_hash": projection_hash,
                "route": route,
                "records": count,
            }
            for (projection, projection_hash, route), count
            in sorted(projection_groups.items())
        ],
        "orthographic_records": 98,
        "perspective_records": 6,
        "orthographic_terrain_base_records": 32,
        "orthographic_terrain_blend_records": 66,
        "perspective_terrain_base_records": 6,
        "perspective_terrain_blend_records": 0,
        "referenced_vertices": 159744,
        "finite_clip_vertices": 159744,
        "positive_w": 158362,
        "negative_w": 1382,
        "near_zero_w": 0,
        "inside_clip": 152548,
        "terrain_base_submissions": 16,
        "terrain_blend_submissions": 33,
        "terrain_bridge_rejections": 0,
        "terrain_program_rejections": 0,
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
        "trace_sha256": EXPECTED_TRACE_SHA256,
        "linked_elf_imports": imports,
        "next_gate": {
            "work_package": "WP-980",
            "scope": (
                "causally suppress only orthographic terrain-base and "
                "terrain-blend submissions before the main-display backend "
                "while retaining every perspective environment draw"
            ),
            "behavior_change": True,
            "expected_orthographic_suppressions": 98,
            "expected_perspective_retentions": 6,
        },
        "orthographic_environment_main_display_causality_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "environment-transform-census-verification.json"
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
