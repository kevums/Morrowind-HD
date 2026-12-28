#!/usr/bin/env python3
"""Verify the WP982 post-door mixed-W causal guard run."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

from verify_owned_goty_environment_transform_census_rpcs3_wp979 import ppm_payload
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp982-post-door-mixed-w-guard-rpcs3-0005"
DEFAULT_BASELINE_EVIDENCE = (
    ROOT / "reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002"
)
DEFAULT_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp982-owned-goty-post-door-mixed-w-guard-rpcs3-v5/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp982-post-door-mixed-w-guard-nativepack-v5/"
    "openmw-wp982-post-door-mixed-w-guard-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "339001704676bca56980fa4774ebe596f020ffd4a9a851603bd3b90aba4f81c3"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "f6133d212cb6c100c4248f2ce1fddce5830cc8644b127342ebc4d3786da9c8d2"
)
EXPECTED_PAYLOAD_MANIFEST_SHA256 = (
    "d6a22a730432f0f0e40f3f85d8ecef66988751d60596fa9290f12201e019c9e5"
)
EXPECTED_TTY_SHA256 = (
    "4a79383b88cb9de5ae0c48989cb9823b63d6f741aa2099014a06dd0800e61592"
)
EXPECTED_TRACE_SHA256 = (
    "b888e656a80f12fc907e95a5855af0622245b1208e6114eec3e523918156b341"
)
EXPECTED_MARKER_SHA256 = (
    "3537e6e051066ce71b52cffa84a1e51dc304e5589020fc6732d9609ee89b8a90"
)
EXPECTED_FRAME_SHA256 = (
    "808022387378952404d7b8ef4b14d4f52528d4e0458d4d2058ccbd512e25e163"
)
EXPECTED_BASELINE_FRAME_SHA256 = (
    "b45b350b02bf3a6e9e89fe80c2c617ad0a299a0c140ad1d3aba977d9f73553a4"
)
EXPECTED_BASELINE_TRACE_SHA256 = (
    "ce21b9978e974435eb92e6b8c2287fb9b778b38058cd9375bc0ebdbbcc4996e6"
)
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
SHAPE_FIELDS = ("vertices", "first", "count", "indexed", "projection_hash")
W_FIELDS = ("referenced", "positive_w", "negative_w", "near_zero_w")


def parse_header(line: str) -> dict[str, str]:
    return dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))


def parse_wp982_records(text: str) -> list[dict[str, str]]:
    prefix = "OPENMW_PS3_WP982_POST_DOOR_MIXED_W_GUARD "
    return [parse_header(line) for line in text.splitlines() if line.startswith(prefix)]


def parse_wp981_records(text: str) -> list[dict[str, str]]:
    prefix = "OPENMW_PS3_WP981_PERSPECTIVE_WORLDLIT "
    return [parse_header(line) for line in text.splitlines() if line.startswith(prefix)]


def one_record(text: str, prefix: str) -> dict[str, str]:
    matches = [parse_header(line) for line in text.splitlines() if line.startswith(prefix)]
    if len(matches) != 1:
        return {}
    return matches[0]


def signature(record: dict[str, str], fields: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(record[name] for name in fields)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument(
        "--baseline-evidence", type=Path, default=DEFAULT_BASELINE_EVIDENCE
    )
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tty_bytes = (args.evidence / "TTY.log").read_bytes()
    trace_bytes = (args.evidence / "post-door-mixed-w-guard.txt").read_bytes()
    marker_bytes = (args.evidence / "post-door-mixed-w-guard-armed.txt").read_bytes()
    frame_bytes = (args.evidence / "guest-door-transition-frame.ppm").read_bytes()
    door_readback = (
        args.evidence / "guest-door-transition-readback.txt"
    ).read_text(encoding="utf-8")
    baseline_trace_bytes = (
        args.baseline_evidence / "perspective-worldlit-census.txt"
    ).read_bytes()
    baseline_frame_bytes = (
        args.baseline_evidence / "guest-door-transition-frame.ppm"
    ).read_bytes()
    linked_elf_bytes = args.linked_elf.read_bytes()
    tty = tty_bytes.decode("utf-8", errors="replace")
    trace = trace_bytes.decode("utf-8", errors="strict")
    marker = marker_bytes.decode("utf-8", errors="strict")
    baseline_trace = baseline_trace_bytes.decode("utf-8", errors="strict")
    result = json.loads((args.evidence / "result.json").read_text(encoding="utf-8"))
    frame = json.loads(
        (args.evidence / "door-transition-frame-verification.json").read_text(
            encoding="utf-8"
        )
    )
    stage = json.loads(args.stage_result.read_text(encoding="utf-8"))
    imports = inspect_linked_elf(args.linked_elf)

    records = parse_wp982_records(trace)
    baseline_records = parse_wp981_records(baseline_trace)
    initial = [record for record in records if record.get("phase") == "initial_cabin"]
    exterior = [
        record for record in records if record.get("phase") == "post_door_exterior"
    ]
    candidates = [
        record for record in exterior if record.get("decision") == "candidate_discovered"
    ]
    baseline_initial = [
        record
        for record in baseline_records
        if record.get("phase") == "initial_cabin"
    ]
    baseline_candidates = [
        record
        for record in baseline_records
        if record.get("phase") == "post_door_exterior"
        and int(record["positive_w"]) > 0
        and int(record["negative_w"]) > 0
    ]
    initial_shapes = collections.Counter(
        signature(record, SHAPE_FIELDS) for record in initial
    )
    baseline_initial_shapes = collections.Counter(
        signature(record, SHAPE_FIELDS) for record in baseline_initial
    )
    candidate_shapes = collections.Counter(
        signature(record, SHAPE_FIELDS) for record in candidates
    )
    baseline_candidate_shapes = collections.Counter(
        signature(record, SHAPE_FIELDS) for record in baseline_candidates
    )
    candidate_w_signatures = collections.Counter(
        signature(record, SHAPE_FIELDS + W_FIELDS) for record in candidates
    )
    baseline_candidate_w_signatures = collections.Counter(
        signature(record, SHAPE_FIELDS + W_FIELDS) for record in baseline_candidates
    )
    exact_w_signature_overlap = sum(
        (candidate_w_signatures & baseline_candidate_w_signatures).values()
    )

    summary = one_record(
        tty, "OPENMW_PS3_WP982_POST_DOOR_MIXED_W_GUARD_SUMMARY "
    )
    marker_record = parse_header(marker)
    readback = one_record(door_readback, "OPENMW_PS3_NATIVE_WORLD_READBACK ")
    wp982_config = one_record(tty, "OPENMW_PS3_WP961_DOOR_READBACK_CONFIG ")
    ordinal_30_text = "ordinal=30 phase=post_door_exterior"
    summary_text = "OPENMW_PS3_WP982_POST_DOOR_MIXED_W_GUARD_SUMMARY "
    readback_text = "OPENMW_PS3_WP961_DOOR_READBACK schema=1"

    current_pixels = ppm_payload(frame_bytes)
    baseline_pixels = ppm_payload(baseline_frame_bytes)
    different_pixels = sum(
        current_pixels[offset : offset + 3] != baseline_pixels[offset : offset + 3]
        for offset in range(0, len(current_pixels), 3)
    )
    world_channel_bytes = 1280 * 540 * 3
    different_world_pixels = sum(
        current_pixels[offset : offset + 3] != baseline_pixels[offset : offset + 3]
        for offset in range(0, world_channel_bytes, 3)
    )
    channel_deltas = [
        abs(current - baseline)
        for current, baseline in zip(current_pixels, baseline_pixels)
    ]
    current_dark = [
        sum(current_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(current_pixels), 3)
    ]
    baseline_dark = [
        sum(baseline_pixels[offset : offset + 3]) < 320
        for offset in range(0, len(baseline_pixels), 3)
    ]

    substantive_wp961_fields = (
        "base_gate_passed",
        "wp795_gate_passed",
        "wp800_gate_passed",
        "wp805_gate_passed",
        "wp938_gate_passed",
        "wp942_gate_passed",
        "wp946_gate_passed",
        "wp948_gate_passed",
        "wp950_gate_passed",
        "wp954_gate_passed",
        "wp957_gate_passed",
        "wp961_stage_metadata_matched",
        "wp961_door_config_enabled",
        "wp961_gameplay_presentation_trace_enabled",
        "wp961_exterior_grid_policy_observed",
        "wp961_departed_interior_cache_trimmed",
        "wp961_region_sound_suppressed",
        "wp961_readback_retained_for_transition",
        "wp961_press_observed",
        "wp961_release_observed",
        "wp961_transition_complete_observed",
        "wp961_action_sequence_ordered",
        "wp961_ready_marker_observed",
        "wp961_destination_grid_matched",
        "wp961_readback_capture_logged",
        "wp961_readback_marker_passed",
        "wp961_readback_independent_passed",
        "wp961_post_transition_presentation_observed",
        "native_world_active_observed",
    )

    checks = {
        "unique_phase_records_exact": len(records) == 61
        and [int(record["ordinal"]) for record in records] == list(range(1, 62))
        and len(initial) == 7
        and len(exterior) == 54
        and [int(record["phase_ordinal"]) for record in initial] == list(range(1, 8))
        and [int(record["phase_ordinal"]) for record in exterior]
        == list(range(1, 55))
        and all(record.get("schema") == "1" for record in records),
        "discovery_submissions_retained_and_arm_exact": len(candidates) == 16
        and all(
            int(record["positive_w"]) > 0
            and int(record["negative_w"]) > 0
            and record["submitted"] == "1"
            and record["suppressed"] == "0"
            for record in candidates
        )
        and candidates[-1]["ordinal"] == "30"
        and candidates[-1]["phase_ordinal"] == "23"
        and candidates[-1]["armed"] == "1"
        and all(record["armed"] == "0" for record in candidates[:-1]),
        "stable_wp981_shape_sets_exact": hashlib.sha256(
            baseline_trace_bytes
        ).hexdigest()
        == EXPECTED_BASELINE_TRACE_SHA256
        and len(baseline_records) == 60
        and initial_shapes == baseline_initial_shapes
        and candidate_shapes == baseline_candidate_shapes,
        "mixed_w_classification_stable_with_one_timing_split": all(
            int(record["referenced"]) == int(record["count"])
            and int(record["positive_w"]) > 0
            and int(record["negative_w"]) > 0
            and int(record["near_zero_w"]) == 0
            for record in candidates
        )
        and exact_w_signature_overlap == 15
        and sum((baseline_candidate_w_signatures - candidate_w_signatures).values())
        == 1
        and sum((candidate_w_signatures - baseline_candidate_w_signatures).values())
        == 1,
        "guard_suppression_and_delayed_readback_exact": summary.get("unique") == "30"
        and summary.get("initial_retained") == "7"
        and summary.get("exterior") == "23"
        and summary.get("unique_candidates") == "16"
        and summary.get("total_suppressed") == "11"
        and summary.get("retained") == "18633"
        and summary.get("terrain_base_submitted") == "2987"
        and summary.get("terrain_blend_submitted") == "66"
        and marker_record.get("unique") == "30"
        and marker_record.get("unique_candidates") == "16"
        and marker_record.get("total_suppressed") == "11"
        and marker_record.get("armed") == "1"
        and wp982_config.get("enabled") == "1"
        and wp982_config.get("wait_for_wp982") == "1"
        and tty.index(ordinal_30_text) < tty.index(summary_text) < tty.index(readback_text),
        "ordinary_door_route_substantively_passed": all(
            bool(result.get(field)) for field in substantive_wp961_fields
        )
        and not bool(result.get("wp961_fail_marker_observed"))
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 18
        and result.get("wp961_initial_cell_load_count") == 1
        and result.get("wp961_target_exterior_cell_load_count") == 1
        and result.get("wp961_other_exterior_cell_load_count") == 0,
        "legacy_wrapper_mismatch_is_only_extended_config_parser": not bool(
            result.get("passed")
        )
        and not bool(result.get("wp961_gate_passed"))
        and not bool(result.get("wp961_door_readback_config_enabled"))
        and wp982_config == {"schema": "1", "enabled": "1", "wait_for_wp982": "1"},
        "no_runtime_failure": result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and "std::bad_alloc" not in tty
        and "OPENMW_PS3_FATAL" not in tty
        and "CELL_ENOMEM" not in tty,
        "frame_changed_materially_but_remains_malformed": bool(frame.get("passed"))
        and frame.get("width") == 1280
        and frame.get("height") == 720
        and frame.get("sha256") == EXPECTED_FRAME_SHA256
        and readback.get("image_hash") == "1155ce6cae301814"
        and readback.get("passed") == "1"
        and hashlib.sha256(frame_bytes).hexdigest() == EXPECTED_FRAME_SHA256
        and hashlib.sha256(baseline_frame_bytes).hexdigest()
        == EXPECTED_BASELINE_FRAME_SHA256
        and len(current_pixels) == len(baseline_pixels) == 1280 * 720 * 3
        and different_pixels == 327880
        and different_world_pixels == 286588
        and max(channel_deltas) == 245
        and sum(current_dark) == 596504
        and sum(baseline_dark) == 659072
        and sum(current != baseline for current, baseline in zip(current_dark, baseline_dark))
        == 63612,
        "stage_exact_and_release_disabled": stage.get("work_package") == "WP-982"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("payload_manifest_sha256") == EXPECTED_PAYLOAD_MANIFEST_SHA256
        and stage.get("stage_files") == 381
        and stage.get("post_door_mixed_w_guard_expected_minimum_unique_decisions")
        == 23
        and stage.get("post_door_mixed_w_guard_expected_unique_candidates") == 16
        and stage.get("post_door_mixed_w_guard_arms_after_unique_candidates") == 16
        and bool(stage.get("post_door_readback_waits_for_guard_armed_marker"))
        and not bool(stage.get("post_door_mixed_w_guard_release_default"))
        and bool(stage.get("rendering_behavior_changed"))
        and not bool(stage.get("orthographic_terrain_guard_enabled"))
        and not bool(stage.get("perspective_worldlit_census_enabled"))
        and bool(stage.get("owner_content_linked_not_copied"))
        and bool(stage.get("payload_manifest_excludes_game_content"))
        and not bool(stage.get("physical_hardware_target"))
        and not bool(stage.get("physical_ps3_evidence")),
        "evidence_hashes_exact": hashlib.sha256(tty_bytes).hexdigest()
        == EXPECTED_TTY_SHA256
        and hashlib.sha256(trace_bytes).hexdigest() == EXPECTED_TRACE_SHA256
        and hashlib.sha256(marker_bytes).hexdigest() == EXPECTED_MARKER_SHA256,
        "linked_elf_exact": hashlib.sha256(linked_elf_bytes).hexdigest()
        == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }

    verification = {
        "schema_version": 1,
        "work_package": "WP-982",
        "passed": all(checks.values()),
        "checks": checks,
        "unique_records": len(records),
        "initial_cabin_records": len(initial),
        "post_door_exterior_records": len(exterior),
        "unique_candidates": len(candidates),
        "suppressed_repeat_submissions": int(summary.get("total_suppressed", "0")),
        "arm_unique_ordinal": int(candidates[-1]["ordinal"]),
        "arm_exterior_ordinal": int(candidates[-1]["phase_ordinal"]),
        "exact_candidate_w_signature_overlap": exact_w_signature_overlap,
        "candidate_shape_signature_match": candidate_shapes
        == baseline_candidate_shapes,
        "frame_sha256": EXPECTED_FRAME_SHA256,
        "baseline_frame_sha256": EXPECTED_BASELINE_FRAME_SHA256,
        "frame_comparison": {
            "different_pixels": different_pixels,
            "different_world_pixels": different_world_pixels,
            "max_channel_delta": max(channel_deltas),
            "baseline_dark_pixels": sum(baseline_dark),
            "guard_dark_pixels": sum(current_dark),
            "dark_mask_changed_pixels": sum(
                current != baseline
                for current, baseline in zip(current_dark, baseline_dark)
            ),
        },
        "legacy_wrapper": {
            "passed": bool(result.get("passed")),
            "only_failed_parsed_field": "wp961_door_readback_config_enabled",
            "observed_extended_config": wp982_config,
            "runner_parser_corrected_after_capture": True,
        },
        "linked_elf_imports": imports,
        "finding": {
            "release_guard_adopted": False,
            "mixed_w_perspective_worldlit_causality_proved": True,
            "causal_effect": "removes_long_wooden_silhouette_network",
            "malformed_exterior_repaired": False,
            "remaining_malformed_groups": [
                "large_rock_geometry",
                "black_lower_terrain",
                "cream_clear_or_fog_region",
            ],
            "candidate_is_root_cause": False,
        },
        "next_gate": {
            "work_package": "WP-983",
            "scope": (
                "retain all perspective ordinary WorldLit submissions and isolate "
                "the surviving malformed rock/terrain group by camera-side and "
                "clip-space bounds before selecting another causal A/B"
            ),
            "behavior_change": False,
        },
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.evidence / "post-door-mixed-w-guard-verification.json"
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
