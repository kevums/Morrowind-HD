#!/usr/bin/env python3
"""Verify the WP980 orthographic-terrain causal guard and negative A/B."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

from verify_owned_goty_environment_transform_census_rpcs3_wp979 import (
    marker,
    parse_records as parse_wp979_records,
    ppm_payload,
)
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = (
    ROOT / "reports/runtime/wp980-orthographic-terrain-guard-rpcs3-0001"
)
DEFAULT_BASELINE_FRAME = (
    ROOT
    / "reports/runtime/wp979-environment-transform-census-rpcs3-0003/"
    "guest-door-transition-frame.ppm"
)
WP979_TRACE = (
    ROOT
    / "reports/runtime/wp979-environment-transform-census-rpcs3-0003/"
    "environment-transform-census.txt"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp980-owned-goty-orthographic-terrain-guard-rpcs3-v1/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp980-orthographic-terrain-guard-nativepack-v1/"
    "openmw-wp980-orthographic-terrain-guard-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "adf76e2f5e7338e92e2951a9b20fc085e302fab44d15b6e7b0eb4c168728b324"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "0199c6a7d3b3a556d9b7770a89d8bfaf64a227d0ae3fdc21e653d20c8210e32b"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "ff6735876fed6d9b339b534e30fe07c881f1f4a13ef93cd953529aefc48a09e9"
)
EXPECTED_TTY_SHA256 = (
    "592b8be9d2597932d82fb426b4eb99a7ce92a9aba942e02598cc5f1914e09287"
)
EXPECTED_TRACE_SHA256 = (
    "9d2cd7880d72f982bc81262f04175421403c89e4fcff7e27f365b58b39c9aed0"
)
EXPECTED_FRAME_SHA256 = (
    "f119747732c29fb34ca4eefb3c039379d9e4a64c92f5abbb4f11457dff9be913"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "43a00ff1b1f40d3b246815becb83cddd5528840cd29b109ccfb8f0b93888df55"
)
EXPECTED_WP979_TRACE_SHA256 = (
    "ba875e8bd39a45f1bf5b7a591d3fb7b8502d2ddd149c8b4fe6c298fc1bb97fd1"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]


def parse_guard_records(text: str) -> list[dict[str, str]]:
    return [
        dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))
        for line in text.splitlines()
        if line.startswith("OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD ")
    ]


def signature(record: dict[str, str]) -> tuple[str, ...]:
    # Mesh and primitive values are process-local addresses.  The candidate
    # identity is the stable draw/geometry/projection tuple; matrix hashes are
    # checked separately because the final three post-door perspective views
    # legitimately reflect the later capture instant in the A/B run.
    return tuple(
        record[name]
        for name in (
            "route",
            "sequence",
            "traversal",
            "geometry",
            "vertices",
            "first",
            "count",
            "indexed",
            "projection",
            "projection_hash",
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--baseline-frame", type=Path, default=DEFAULT_BASELINE_FRAME)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    trace_bytes = (args.evidence / "orthographic-terrain-guard.txt").read_bytes()
    frame_bytes = (args.evidence / "guest-door-transition-frame.ppm").read_bytes()
    baseline_frame_bytes = args.baseline_frame.read_bytes()
    wp979_trace_bytes = WP979_TRACE.read_bytes()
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
    records = parse_guard_records(trace)
    summary = marker(
        tty, "OPENMW_PS3_WP980_ORTHOGRAPHIC_TERRAIN_GUARD_SUMMARY"
    )

    groups = collections.Counter(
        (
            record["projection"],
            record["projection_hash"],
            record["route"],
            record["decision"],
            record["submitted"],
            record["suppressed"],
        )
        for record in records
    )
    expected_groups = collections.Counter(
        {
            (
                "orthographic",
                "5c6399efc93f3a5f",
                "terrain_base",
                "suppressed",
                "0",
                "1",
            ): 16,
            (
                "orthographic",
                "5c6399efc93f3a5f",
                "terrain_blend",
                "suppressed",
                "0",
                "1",
            ): 33,
            (
                "orthographic",
                "388baa1b0d4fbe3a",
                "terrain_base",
                "suppressed",
                "0",
                "1",
            ): 16,
            (
                "orthographic",
                "388baa1b0d4fbe3a",
                "terrain_blend",
                "suppressed",
                "0",
                "1",
            ): 33,
            (
                "perspective",
                "11a107ac15cb05cb",
                "terrain_base",
                "retained",
                "1",
                "0",
            ): 6,
        }
    )
    wp979_records = parse_wp979_records(wp979_trace_bytes.decode("utf-8"))
    wp979_headers = [record["header"] for record in wp979_records]
    matrix_hash_matches = [
        current["matrix_hash"] == baseline["matrix_hash"]
        for current, baseline in zip(records, wp979_headers)
    ]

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
        "summary_marker_exact": summary.get("schema") == "1"
        and summary.get("expected_unique") == "104"
        and summary.get("expected_suppressed") == "98"
        and summary.get("expected_retained") == "6"
        and summary.get("diagnostic_submissions") == "0"
        and summary.get("suppressed") == "98"
        and summary.get("suppressed_base") == "32"
        and summary.get("suppressed_blend") == "66"
        and summary.get("retained") == "6"
        and summary.get("retained_base") == "6"
        and summary.get("retained_blend") == "0"
        and summary.get("terrain_base_submitted") == "6"
        and summary.get("terrain_blend_submitted") == "0"
        and summary.get("last_resource") == "0",
        "guard_records_exact": len(records) == 104
        and [int(record["ordinal"]) for record in records] == list(range(1, 105))
        and all(record.get("schema") == "1" for record in records)
        and groups == expected_groups,
        "candidate_set_matches_wp979_exact": hashlib.sha256(
            wp979_trace_bytes
        ).hexdigest()
        == EXPECTED_WP979_TRACE_SHA256
        and len(wp979_headers) == len(records) == 104
        and [signature(record) for record in records]
        == [signature(record) for record in wp979_headers],
        "baseline_matrix_relationship_exact": sum(matrix_hash_matches) == 101
        and all(matrix_hash_matches[:101])
        and not any(matrix_hash_matches[101:])
        and all(
            record["projection"] == "perspective"
            for record in records[101:]
        ),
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
        "negative_causal_frame_exact": hashlib.sha256(
            baseline_frame_bytes
        ).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 1332
        and max(channel_deltas) == 1
        and sum(current_dark) == sum(baseline_dark) == 659072
        and current_dark == baseline_dark,
        "stage_exact": stage.get("work_package") == "WP-980"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256")
        == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 381
        and stage.get("terrain_blend_selected_layers") == [1, 2, 3]
        and stage.get("orthographic_terrain_guard_expected_unique_decisions")
        == 104
        and stage.get("orthographic_terrain_guard_expected_suppressions") == 98
        and stage.get("orthographic_terrain_guard_expected_perspective_retentions")
        == 6
        and stage.get("orthographic_terrain_guard_record_limit") == 256
        and stage.get("orthographic_terrain_guard_diagnostic_submissions") == 0
        and not bool(stage.get("orthographic_terrain_guard_release_default"))
        and bool(stage.get("ordinary_worldlit_unchanged"))
        and "wp979-environment-transform-census.enabled"
        not in stage.get("enabled_sentinels", [])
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
        "work_package": "WP-980",
        "passed": all(checks.values()),
        "checks": checks,
        "records": len(records),
        "baseline_matrix_hash_matches": sum(matrix_hash_matches),
        "baseline_matrix_hash_mismatch_ordinals": [
            ordinal
            for ordinal, matched in enumerate(matrix_hash_matches, start=1)
            if not matched
        ],
        "record_limit": 256,
        "projection_groups": [
            {
                "projection": projection,
                "projection_hash": projection_hash,
                "route": route,
                "decision": decision,
                "submitted": int(submitted),
                "suppressed": int(suppressed),
                "records": count,
            }
            for (
                projection,
                projection_hash,
                route,
                decision,
                submitted,
                suppressed,
            ), count in sorted(groups.items())
        ],
        "orthographic_suppressions": 98,
        "orthographic_terrain_base_suppressions": 32,
        "orthographic_terrain_blend_suppressions": 66,
        "perspective_retentions": 6,
        "perspective_terrain_base_retentions": 6,
        "perspective_terrain_blend_retentions": 0,
        "terrain_base_submissions_after_guard": 6,
        "terrain_blend_submissions_after_guard": 0,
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
            "orthographic_terrain_passes_cause_malformed_silhouette": False,
            "candidate_disproved": True,
            "production_suppression_adopted": False,
            "malformed_exterior_repaired": False,
        },
        "next_gate": {
            "work_package": "WP-981",
            "scope": (
                "record a dedicated post-door perspective WorldLit geometry and "
                "transform census without changing rendering"
            ),
            "behavior_change": False,
            "reason": (
                "WP971's 128-record ceiling filled with the initial perspective "
                "and two exterior orthographic groups before exterior perspective "
                "ordinary draws could be observed"
            ),
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "orthographic-terrain-guard-verification.json"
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
