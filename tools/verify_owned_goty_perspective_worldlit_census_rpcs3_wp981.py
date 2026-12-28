#!/usr/bin/env python3
"""Verify the WP981 perspective ordinary-WorldLit census."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

from verify_owned_goty_environment_transform_census_rpcs3_wp979 import ppm_payload
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp979-environment-transform-census-rpcs3-0003/"
    "guest-door-transition-frame.ppm"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp981-owned-goty-perspective-worldlit-census-rpcs3-v2/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp981-perspective-worldlit-census-nativepack-v2/"
    "openmw-wp981-perspective-worldlit-census-linked.elf"
)
WP971_TRACE = (
    ROOT
    / "reports/runtime/wp971-ordinary-geometry-boundary-rpcs3-0006/"
    "guest-ordinary-geometry-boundary.txt"
)
EXPECTED_EBOOT_SHA256 = (
    "1e114f1d7579f340f0dc814d9a536c23db8858ce3dd8724e160359f1838858d9"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "5ec51bd7e2f1969accc19264235db56c0c4c4d391aa88af68d23323e83a52d19"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "b04b5041e43361a4a647aaad689051666192f4ed6de0d557206288bc9631c7ea"
)
EXPECTED_TTY_SHA256 = (
    "4197431aacdaef573e023f652f7265a3af5536f68adc0f9e4f0c3888c4effb61"
)
EXPECTED_TRACE_SHA256 = (
    "ce21b9978e974435eb92e6b8c2287fb9b778b38058cd9375bc0ebdbbcc4996e6"
)
EXPECTED_FRAME_SHA256 = (
    "b45b350b02bf3a6e9e89fe80c2c617ad0a299a0c140ad1d3aba977d9f73553a4"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "43a00ff1b1f40d3b246815becb83cddd5528840cd29b109ccfb8f0b93888df55"
)
EXPECTED_WP971_TRACE_SHA256 = (
    "523e36a1f29de1ac11f00f4984f6d2f11e66ff9a0e0813b854e0bcae29f29e25"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
PERSPECTIVE_PROJECTION = (
    "0x3fa646e1,0x00000000,0x00000000,0x00000000,"
    "0x00000000,0x3fddb3d7,0x00000000,0x00000000,"
    "0x00000000,0x00000000,0xbf802004,0xc0001002,"
    "0x00000000,0x00000000,0xbf800000,0x00000000"
)
MIXED_W_ORDINALS = [2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 19, 25, 26, 27, 29, 30]


def parse_records(text: str) -> list[dict[str, object]]:
    lines = text.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("OPENMW_PS3_WP981_PERSPECTIVE_WORLDLIT ")
    ]
    records: list[dict[str, object]] = []
    for ordinal, start in enumerate(starts):
        end = starts[ordinal + 1] if ordinal + 1 < len(starts) else len(lines)
        detail_lines = lines[start + 1 : end]
        header = dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", lines[start]))
        fields = dict(
            pair
            for line in detail_lines
            for pair in re.findall(r"([a-z0-9_]+)=([^\s]+)", line)
        )
        named = dict(line.split("=", 1) for line in detail_lines)
        records.append(
            {
                "header": header,
                "fields": fields,
                "named": named,
                "detail_lines": len(detail_lines),
            }
        )
    return records


def parse_wp971_perspective_records(text: str) -> list[dict[str, str]]:
    lines = text.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("OPENMW_PS3_WP971_ORDINARY_GEOMETRY ")
    ]
    records: list[dict[str, str]] = []
    for start in starts:
        if lines[start + 2].split("=", 1)[1] != PERSPECTIVE_PROJECTION:
            continue
        header = dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", lines[start]))
        bounds = dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", lines[start + 1]))
        records.append(header | bounds)
    return records


def stable_geometry_signature(record: dict[str, str]) -> tuple[str, ...]:
    # Mesh, primitive, geometry handle, sequence, and traversal are process- or
    # observation-local.  Shape, byte, index, and object bounds are stable.
    return tuple(
        record[name]
        for name in (
            "vertices",
            "first",
            "count",
            "indexed",
            "vertex_bytes",
            "index_bytes",
            "index_min",
            "index_max",
            "object_min",
            "object_max",
        )
    )


def bits_float(token: str) -> float:
    return struct.unpack(">f", int(token, 16).to_bytes(4, "big"))[0]


def max_abs_range(value: str) -> float:
    return max(abs(bits_float(token)) for token in value.split(","))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--baseline-frame", type=Path, default=DEFAULT_BASELINE_FRAME)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    trace_bytes = (args.evidence / "perspective-worldlit-census.txt").read_bytes()
    frame_bytes = (args.evidence / "guest-door-transition-frame.ppm").read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    wp971_trace_bytes = WP971_TRACE.read_bytes()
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
    fields = [record["fields"] for record in records]
    initial_records = [
        record for record in records if record["header"]["phase"] == "initial_cabin"
    ]
    exterior_records = [
        record
        for record in records
        if record["header"]["phase"] == "post_door_exterior"
    ]
    mixed_records = [
        record
        for record in records
        if int(record["header"]["positive_w"]) > 0
        and int(record["header"]["negative_w"]) > 0
    ]
    mixed_ordinals = [int(record["header"]["ordinal"]) for record in mixed_records]
    wp971_records = parse_wp971_perspective_records(
        wp971_trace_bytes.decode("utf-8", errors="strict")
    )
    wp981_initial_signatures = collections.Counter(
        stable_geometry_signature(record["header"] | record["fields"])
        for record in initial_records
    )
    wp971_signatures = collections.Counter(
        stable_geometry_signature(record) for record in wp971_records
    )
    ndc_extremes = [
        {
            "ordinal": int(record["header"]["ordinal"]),
            "phase": record["header"]["phase"],
            "phase_ordinal": int(record["header"]["phase_ordinal"]),
            "max_abs_ndc": max(
                max_abs_range(record["named"]["ndc_min"]),
                max_abs_range(record["named"]["ndc_max"]),
            ),
        }
        for record in records
    ]
    ndc_extremes.sort(key=lambda item: item["max_abs_ndc"], reverse=True)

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
        "records_and_phases_exact": len(records) == 60
        and [int(header["ordinal"]) for header in headers] == list(range(1, 61))
        and len(initial_records) == 7
        and len(exterior_records) == 53
        and [int(record["header"]["phase_ordinal"]) for record in initial_records]
        == list(range(1, 8))
        and [int(record["header"]["phase_ordinal"]) for record in exterior_records]
        == list(range(1, 54))
        and all(record["detail_lines"] == 24 for record in records),
        "successful_perspective_ordinary_worldlit_scope_exact": all(
            header.get("schema") == "1"
            and header.get("submitted") == "1"
            and header.get("projection_hash") == "11a107ac15cb05cb"
            and record["named"].get("projection_matrix") == PERSPECTIVE_PROJECTION
            for header, record in zip(headers, records)
        )
        and len(
            {
                (header["phase"], header["mesh"], header["primitive"])
                for header in headers
            }
        )
        == 60,
        "initial_cabin_matches_wp971_stable_geometry_exact": hashlib.sha256(
            wp971_trace_bytes
        ).hexdigest()
        == EXPECTED_WP971_TRACE_SHA256
        and len(wp971_records) == 7
        and wp981_initial_signatures == wp971_signatures,
        "indices_and_transform_results_exact": all(
            header["indexed"] == "1"
            and int(header["index_min"]) == 0
            and int(header["index_max"]) < int(header["vertices"])
            and int(header["referenced"]) == int(header["count"])
            and int(header["finite"]) == int(header["referenced"])
            and int(header["near_zero_w"]) == 0
            for header in headers
        )
        and sum(int(header["vertices"]) for header in headers) == 11215
        and sum(int(header["count"]) for header in headers) == 40203
        and sum(int(header["referenced"]) for header in headers) == 40203
        and sum(int(header["finite"]) for header in headers) == 40203
        and sum(int(header["positive_w"]) for header in headers) == 31170
        and sum(int(header["negative_w"]) for header in headers) == 9033
        and sum(int(header["near_zero_w"]) for header in headers) == 0
        and sum(int(header["inside_clip"]) for header in headers) == 22731,
        "deep_state_and_matrix_fields_present": all(
            required.issubset(record["fields"])
            for record in records
            for required in [
                {
                    "texture_width",
                    "texture_height",
                    "texture_format",
                    "texture_type",
                    "texture_first",
                    "source_mips",
                    "native_mips",
                    "depth_test",
                    "depth_write",
                    "cull",
                    "blend",
                    "alpha_test",
                    "lights",
                    "shadow_bindings",
                    "material_present",
                    "fog_start",
                    "fog_scale",
                    "projection_matrix",
                    "model_view_matrix",
                    "mvp_matrix",
                    "texture_matrix",
                }
            ]
        ),
        "mixed_w_candidate_set_exact": mixed_ordinals == MIXED_W_ORDINALS
        and len(mixed_records) == 20
        and sum(
            record["header"]["phase"] == "initial_cabin"
            for record in mixed_records
        )
        == 4
        and sum(
            record["header"]["phase"] == "post_door_exterior"
            for record in mixed_records
        )
        == 16
        and ndc_extremes[0]["ordinal"] == 30
        and ndc_extremes[0]["phase"] == "post_door_exterior"
        and ndc_extremes[0]["phase_ordinal"] == 23
        and ndc_extremes[0]["max_abs_ndc"] == 2223.591796875,
        "ordinary_door_route_passed": bool(result.get("wp961_gate_passed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws", 0) >= 18,
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "frame_valid_and_observation_only": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and hashlib.sha256(frame_bytes).hexdigest() == EXPECTED_FRAME_SHA256
        and frame.get("world_region_nonblack_pixels") == 552255
        and hashlib.sha256(baseline_frame_bytes).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 3439
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-981"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 381
        and stage.get("perspective_worldlit_census_expected_records") == 60
        and stage.get("perspective_worldlit_census_initial_cabin_records_expected")
        == 7
        and stage.get(
            "perspective_worldlit_census_post_door_exterior_records_expected"
        )
        == 53
        and stage.get("perspective_worldlit_census_mixed_w_records_expected") == 20
        and stage.get("perspective_worldlit_census_unique_key")
        == "phase_mesh_primitive"
        and stage.get("perspective_worldlit_census_record_limit") == 256
        and stage.get("perspective_worldlit_census_diagnostic_submissions") == 0
        and not bool(stage.get("perspective_worldlit_census_release_default"))
        and not bool(stage.get("rendering_behavior_changed"))
        and not bool(stage.get("orthographic_terrain_guard_enabled"))
        and "wp980-orthographic-terrain-guard.enabled"
        not in stage.get("enabled_sentinels", [])
        and bool(stage.get("owner_content_linked_not_copied"))
        and bool(stage.get("payload_manifest_excludes_game_content"))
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
        "work_package": "WP-981",
        "passed": all(checks.values()),
        "checks": checks,
        "records": len(records),
        "record_limit": 256,
        "initial_cabin_records": len(initial_records),
        "post_door_exterior_records": len(exterior_records),
        "referenced_vertices": sum(int(header["referenced"]) for header in headers),
        "finite_clip_vertices": sum(int(header["finite"]) for header in headers),
        "positive_w": sum(int(header["positive_w"]) for header in headers),
        "negative_w": sum(int(header["negative_w"]) for header in headers),
        "near_zero_w": sum(int(header["near_zero_w"]) for header in headers),
        "inside_clip": sum(int(header["inside_clip"]) for header in headers),
        "mixed_w_records": len(mixed_records),
        "initial_cabin_mixed_w_records": sum(
            record["header"]["phase"] == "initial_cabin"
            for record in mixed_records
        ),
        "post_door_exterior_mixed_w_records": sum(
            record["header"]["phase"] == "post_door_exterior"
            for record in mixed_records
        ),
        "mixed_w_ordinals": mixed_ordinals,
        "largest_ndc_extremes": ndc_extremes[:10],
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
        "finding": {
            "observation_only": True,
            "malformed_exterior_repaired": False,
            "mixed_w_perspective_worldlit_causality_proved": False,
            "post_door_mixed_w_groups_selected_for_causal_ab": 16,
        },
        "next_gate": {
            "work_package": "WP-982",
            "scope": (
                "under a release-disabled diagnostic, suppress only the sixteen "
                "post-door perspective ordinary-WorldLit identities that straddle "
                "clip-space W; retain the cabin, same-side exterior WorldLit, and "
                "all terrain/environment submissions, then compare an independent "
                "frame against WP981"
            ),
            "behavior_change": True,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "perspective-worldlit-census-verification.json"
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
