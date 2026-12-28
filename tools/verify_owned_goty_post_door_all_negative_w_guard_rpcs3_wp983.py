#!/usr/bin/env python3
"""Verify the aligned WP983 all-negative-W control/guard pair."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_owned_goty_environment_transform_census_rpcs3_wp979 import ppm_payload
from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = (
    ROOT / "reports/runtime/wp983-post-door-all-negative-w-control-rpcs3-0006"
)
DEFAULT_GUARD = (
    ROOT / "reports/runtime/wp983-post-door-all-negative-w-guard-rpcs3-0004"
)
DEFAULT_CONTROL_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp983-owned-goty-post-door-all-negative-w-control-rpcs3-v5/result.json"
)
DEFAULT_GUARD_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp983-owned-goty-post-door-all-negative-w-guard-rpcs3-v5/result.json"
)
DEFAULT_LINKED_ELF = (
    ROOT
    / "artifacts/diagnostics/"
    "wp983-post-door-all-negative-w-guard-nativepack-v5/"
    "openmw-wp983-post-door-all-negative-w-guard-linked.elf"
)
EXPECTED_EBOOT_SHA256 = (
    "59522f062ac0ba8fcbbf24dea1c88e5ab38c85c17d356013e8ce2c55b43eb26d"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "e72b6bc1d82ff6a24960fcdf9a7a0ec9642392390da1c6cc491544dbd259f866"
)
EXPECTED_CONTROL_PAYLOAD_SHA256 = (
    "b12d53a67d889acb6f21473c4f11fa2bde9526c78c3371b2f4d2ba3eb42e870c"
)
EXPECTED_GUARD_PAYLOAD_SHA256 = (
    "678e5a861d8393b5fd88b4930a835b15acd88060eb805cc3200fdc42348bb3a6"
)
EXPECTED_HASHES = {
    "control_tty": "6db4d3f437a3853e7a8e4dc24a6aa64201595505d2a30d3133b0eaf9e72b4c58",
    "control_trace": "d1d8d29671f5ab5c308eb91b29a0bfb0e6dbeefe20b43ceddfd45cc3cc87580b",
    "control_marker": "153a1d219a0077dfc5a92b4881ffdba0717a5620b16d4d77e65d745d7ea1faa3",
    "control_frame": "56a9253472012b200ab7bf26943d801fc04a0c1ce4da5d89510e2b4d4518d178",
    "guard_tty": "8738e02f042c717adb941836f725f939555b3616f43c8c3d9dcc77a5104c1c45",
    "guard_trace": "176865f7a076091a64f97da983b17b1f6e2ea7aaa1621cae8b31747ce26e7f08",
    "guard_marker": "5ecd765fe791f01883cb7973665f3e0be5f8ea8b4d1654bb9cacdf615c57c872",
    "guard_frame": "c70dc35679b04a82d0a9e0c7a02028fdf57ddfafe3cc9e7dd3183df5c3fe7e6d",
    "camera_complete": "48851df03159aebdcdc0bf9f6ed7a46ec2390773c720b67df804e45093add71f",
}
EXPECTED_IMPORT_COUNTS = [87, 82, 47, 28, 36, 136, 8, 119, 26, 55, 16]
RECORD_PREFIX = "OPENMW_PS3_WP983_POST_DOOR_ALL_NEGATIVE_W_GUARD "
SUMMARY_PREFIX = "OPENMW_PS3_WP983_POST_DOOR_ALL_NEGATIVE_W_GUARD_SUMMARY "
READBACK_PREFIX = "OPENMW_PS3_NATIVE_WORLD_READBACK "
CAMERA_PREFIX = "OPENMW_PS3_WP983_CAMERA_TOGGLE "
CAMERA_CONFIG_PREFIX = "OPENMW_PS3_WP983_CAMERA_TOGGLE_CONFIG "
SHAPE_FIELDS = (
    "vertices",
    "first",
    "count",
    "indexed",
    "projection_hash",
    "matrix_hash",
    "referenced",
    "positive_w",
    "negative_w",
    "near_zero_w",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_header(line: str) -> dict[str, str]:
    return dict(re.findall(r"([a-z0-9_]+)=([^\s]+)", line))


def one_record(text: str, prefix: str) -> dict[str, str]:
    matches = [parse_header(line) for line in text.splitlines() if line.startswith(prefix)]
    return matches[0] if len(matches) == 1 else {}


def prefix_records(text: str, prefix: str) -> list[dict[str, str]]:
    return [parse_header(line) for line in text.splitlines() if line.startswith(prefix)]


def records_before_summary(text: str) -> list[dict[str, str]]:
    return prefix_records(text[: text.index(SUMMARY_PREFIX)], RECORD_PREFIX)


def signature(record: dict[str, str]) -> tuple[str, ...]:
    return tuple(record[field] for field in SHAPE_FIELDS)


def read_pair(root: Path) -> dict[str, object]:
    tty_bytes = (root / "TTY.log").read_bytes()
    trace_bytes = (root / "post-door-all-negative-w-guard.txt").read_bytes()
    marker_bytes = (root / "post-door-all-negative-w-guard-armed.txt").read_bytes()
    complete_bytes = (root / "wp983-camera-toggle-complete.txt").read_bytes()
    frame_bytes = (root / "guest-door-transition-frame.ppm").read_bytes()
    present_text = (root / "guest-native-world-present-trace.txt").read_text(
        encoding="utf-8"
    )
    return {
        "tty_bytes": tty_bytes,
        "tty": tty_bytes.decode("utf-8", errors="replace"),
        "trace_bytes": trace_bytes,
        "marker_bytes": marker_bytes,
        "marker": parse_header(marker_bytes.decode("utf-8", errors="strict")),
        "complete_bytes": complete_bytes,
        "complete": parse_header(complete_bytes.decode("utf-8", errors="strict")),
        "frame_bytes": frame_bytes,
        "frame": json.loads(
            (root / "door-transition-frame-verification.json").read_text(
                encoding="utf-8"
            )
        ),
        "result": json.loads((root / "result.json").read_text(encoding="utf-8")),
        "present": prefix_records(
            present_text, "OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE "
        )[-1],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-evidence", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--guard-evidence", type=Path, default=DEFAULT_GUARD)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--guard-stage", type=Path, default=DEFAULT_GUARD_STAGE)
    parser.add_argument("--linked-elf", type=Path, default=DEFAULT_LINKED_ELF)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = read_pair(args.control_evidence)
    guard = read_pair(args.guard_evidence)
    control_stage = json.loads(args.control_stage.read_text(encoding="utf-8"))
    guard_stage = json.loads(args.guard_stage.read_text(encoding="utf-8"))
    linked_elf_bytes = args.linked_elf.read_bytes()
    imports = inspect_linked_elf(args.linked_elf)

    control_tty = str(control["tty"])
    guard_tty = str(guard["tty"])
    control_records = records_before_summary(control_tty)
    guard_records = records_before_summary(guard_tty)
    control_candidates = [
        record for record in control_records if record.get("all_negative_w") == "1"
    ]
    guard_candidates = [
        record for record in guard_records if record.get("all_negative_w") == "1"
    ]
    control_summary = one_record(control_tty, SUMMARY_PREFIX)
    guard_summary = one_record(guard_tty, SUMMARY_PREFIX)
    control_camera = prefix_records(control_tty, CAMERA_PREFIX)
    guard_camera = prefix_records(guard_tty, CAMERA_PREFIX)
    control_camera_config = one_record(control_tty, CAMERA_CONFIG_PREFIX)
    guard_camera_config = one_record(guard_tty, CAMERA_CONFIG_PREFIX)

    control_pixels = ppm_payload(bytes(control["frame_bytes"]))
    guard_pixels = ppm_payload(bytes(guard["frame_bytes"]))
    different_pixels = sum(
        control_pixels[offset : offset + 3] != guard_pixels[offset : offset + 3]
        for offset in range(0, len(control_pixels), 3)
    )
    world_bytes = 1280 * 540 * 3
    different_world_pixels = sum(
        control_pixels[offset : offset + 3] != guard_pixels[offset : offset + 3]
        for offset in range(0, world_bytes, 3)
    )
    max_channel_delta = max(
        abs(left - right) for left, right in zip(control_pixels, guard_pixels)
    )
    cream = bytes.fromhex("f5ebe0")
    blue = bytes.fromhex("cee3ff")
    control_pixel_triplets = [
        control_pixels[offset : offset + 3]
        for offset in range(0, len(control_pixels), 3)
    ]
    guard_pixel_triplets = [
        guard_pixels[offset : offset + 3]
        for offset in range(0, len(guard_pixels), 3)
    ]
    cream_pixels = sum(pixel == cream for pixel in control_pixel_triplets)
    blue_pixels = sum(pixel == blue for pixel in guard_pixel_triplets)
    cream_to_blue = sum(
        left == cream and right == blue
        for left, right in zip(control_pixel_triplets, guard_pixel_triplets)
    )

    expected_camera = [
        ("press", "1", None),
        ("release", "1", None),
        ("press", "2", None),
        ("release", "2", "1"),
    ]
    substantive_result_fields = (
        "passed",
        "wp961_gate_passed",
        "wp961_stage_metadata_matched",
        "wp961_door_config_enabled",
        "wp961_door_readback_config_enabled",
        "wp961_exterior_grid_policy_observed",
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

    def camera_exact(records: list[dict[str, str]]) -> bool:
        return len(records) == 4 and all(
            record.get("stage") == stage
            and record.get("cycle") == cycle
            and record.get("device") == "1"
            and record.get("button") == "rightstick"
            and record.get("action") == "30"
            and record.get("grid_x") == "16"
            and record.get("grid_y") == "4"
            and record.get("complete_written") == complete
            for record, (stage, cycle, complete) in zip(records, expected_camera)
        )

    checks = {
        "same_verified_cell_image": control_stage.get("eboot_sha256")
        == guard_stage.get("eboot_sha256")
        == EXPECTED_EBOOT_SHA256
        and control_stage.get("linked_elf_sha256")
        == guard_stage.get("linked_elf_sha256")
        == EXPECTED_LINKED_ELF_SHA256,
        "stage_modes_exact_and_release_disabled": control_stage.get(
            "post_door_all_negative_w_diagnostic_mode"
        )
        == "control"
        and guard_stage.get("post_door_all_negative_w_diagnostic_mode") == "guard"
        and control_stage.get("payload_manifest_sha256")
        == EXPECTED_CONTROL_PAYLOAD_SHA256
        and guard_stage.get("payload_manifest_sha256")
        == EXPECTED_GUARD_PAYLOAD_SHA256
        and control_stage.get("stage_files") == guard_stage.get("stage_files") == 381
        and not bool(control_stage.get("post_door_all_negative_w_guard_release_default"))
        and not bool(guard_stage.get("post_door_all_negative_w_guard_release_default"))
        and not bool(control_stage.get("physical_hardware_target"))
        and not bool(guard_stage.get("physical_hardware_target")),
        "ordinary_door_routes_passed": all(
            all(bool(pair["result"].get(field)) for field in substantive_result_fields)
            and pair["result"].get("fatal_lines") == 0
            and pair["result"].get("cell_enomem_lines") == 0
            and pair["result"].get("wp961_destination_grid_x") == 16
            and pair["result"].get("wp961_destination_grid_y") == 4
            and pair["result"].get("wp961_post_transition_frame_world_draws") == 18
            for pair in (control, guard)
        ),
        "two_camera_cycles_complete_before_readback": camera_exact(control_camera)
        and camera_exact(guard_camera)
        and control_camera_config == guard_camera_config
        and control_camera_config.get("cycles") == "2"
        and control_camera_config.get("delay_seconds") == "1.0"
        and control_camera_config.get("repeat_delay_seconds") == "2.0"
        and control["complete"] == guard["complete"]
        == {
            "schema": "1",
            "cycles": "2",
            "grid_x": "16",
            "grid_y": "4",
            "completed": "1",
        }
        and all(
            tty.index("cycle=2 grid_x=16 grid_y=4 complete_written=1")
            < tty.index(SUMMARY_PREFIX)
            < tty.index("OPENMW_PS3_WP961_DOOR_READBACK schema=1")
            for tty in (control_tty, guard_tty)
        ),
        "matched_unique_identity_set_at_capture": len(control_records) == 70
        and len(guard_records) == 70
        and [int(record["ordinal"]) for record in control_records]
        == [int(record["ordinal"]) for record in guard_records]
        == list(range(1, 71))
        and sum(record.get("phase") == "initial_cabin" for record in control_records)
        == sum(record.get("phase") == "initial_cabin" for record in guard_records)
        == 7
        and sum(
            record.get("phase") == "post_door_exterior" for record in control_records
        )
        == sum(record.get("phase") == "post_door_exterior" for record in guard_records)
        == 63,
        "all_negative_candidate_exact_and_outside_clip_volume": len(
            control_candidates
        )
        == len(guard_candidates)
        == 1
        and signature(control_candidates[0]) == signature(guard_candidates[0])
        == (
            "107",
            "0",
            "372",
            "1",
            "11a107ac15cb05cb",
            "d4b4570bac4089bd",
            "372",
            "0",
            "372",
            "0",
        )
        and control_candidates[0].get("ordinal")
        == guard_candidates[0].get("ordinal")
        == "47"
        and control_candidates[0].get("phase_ordinal")
        == guard_candidates[0].get("phase_ordinal")
        == "40",
        "control_guard_intervention_exact": control_summary.get("mode") == "control"
        and guard_summary.get("mode") == "guard"
        and all(
            summary.get("unique") == "70"
            and summary.get("initial_retained") == "7"
            and summary.get("exterior") == "63"
            and summary.get("unique_candidates") == "1"
            and summary.get("candidate_repeats") == "1"
            and summary.get("terrain_blend_submitted") == "66"
            for summary in (control_summary, guard_summary)
        )
        and control_summary.get("total_suppressed") == "0"
        and guard_summary.get("total_suppressed") == "1"
        and control["marker"].get("mode") == "control"
        and guard["marker"].get("mode") == "guard"
        and control["marker"].get("total_suppressed") == "0"
        and guard["marker"].get("total_suppressed") == "1",
        "frame_pair_exact_but_not_causally_aligned": control["frame"].get("passed")
        and guard["frame"].get("passed")
        and control["frame"].get("sha256") == EXPECTED_HASHES["control_frame"]
        and guard["frame"].get("sha256") == EXPECTED_HASHES["guard_frame"]
        and different_pixels == 603297
        and different_world_pixels == 538143
        and max_channel_delta == 255
        and cream_pixels == 287375
        and blue_pixels == 287377
        and cream_to_blue == 287321
        and control["present"].get("frames") == "193"
        and guard["present"].get("frames") == "196",
        "evidence_hashes_exact": sha256(bytes(control["tty_bytes"]))
        == EXPECTED_HASHES["control_tty"]
        and sha256(bytes(control["trace_bytes"])) == EXPECTED_HASHES["control_trace"]
        and sha256(bytes(control["marker_bytes"])) == EXPECTED_HASHES["control_marker"]
        and sha256(bytes(control["complete_bytes"]))
        == EXPECTED_HASHES["camera_complete"]
        and sha256(bytes(control["frame_bytes"])) == EXPECTED_HASHES["control_frame"]
        and sha256(bytes(guard["tty_bytes"])) == EXPECTED_HASHES["guard_tty"]
        and sha256(bytes(guard["trace_bytes"])) == EXPECTED_HASHES["guard_trace"]
        and sha256(bytes(guard["marker_bytes"])) == EXPECTED_HASHES["guard_marker"]
        and sha256(bytes(guard["complete_bytes"]))
        == EXPECTED_HASHES["camera_complete"]
        and sha256(bytes(guard["frame_bytes"])) == EXPECTED_HASHES["guard_frame"],
        "linked_elf_exact": sha256(linked_elf_bytes) == EXPECTED_LINKED_ELF_SHA256
        and bool(imports["passed"])
        and imports["osabi"] == 0x66
        and imports["import_counts"] == EXPECTED_IMPORT_COUNTS
        and imports["import_count_total"] == 640,
    }

    verification = {
        "schema_version": 1,
        "work_package": "WP-983",
        "passed": all(checks.values()),
        "checks": checks,
        "accepted_control_evidence": str(args.control_evidence.relative_to(ROOT)),
        "accepted_guard_evidence": str(args.guard_evidence.relative_to(ROOT)),
        "candidate": {
            "unique_ordinal": 47,
            "exterior_ordinal": 40,
            "vertices": 107,
            "indices": 372,
            "positive_w": 0,
            "negative_w": 372,
            "near_zero_w": 0,
            "projection_hash": "11a107ac15cb05cb",
            "matrix_hash": "d4b4570bac4089bd",
            "appears_only_after_third_person_toggle": True,
            "canonical_clip_volume_intersection_possible": False,
        },
        "intervention": {
            "control_candidate_repeats": 1,
            "control_suppressed": 0,
            "guard_candidate_repeats": 1,
            "guard_suppressed": 1,
            "same_binary": True,
            "release_default": False,
        },
        "frame_comparison": {
            "control_sha256": EXPECTED_HASHES["control_frame"],
            "guard_sha256": EXPECTED_HASHES["guard_frame"],
            "different_pixels": different_pixels,
            "different_world_pixels": different_world_pixels,
            "max_channel_delta": max_channel_delta,
            "control_presentations": 193,
            "guard_presentations": 196,
            "control_clear_rgb": "f5ebe0",
            "guard_clear_rgb": "cee3ff",
            "control_clear_pixels": cream_pixels,
            "guard_clear_pixels": blue_pixels,
            "direct_clear_color_transition_pixels": cream_to_blue,
            "causal_attribution_accepted": False,
            "manual_visual_finding": (
                "Both aligned captures retain the same malformed shipwreck, "
                "rock, black lower terrain, and third-person player geometry; "
                "the dominant visible difference is cream versus blue clear/fog."
            ),
        },
        "finding": {
            "release_guard_adopted": False,
            "all_negative_w_candidate_is_root_cause": False,
            "all_negative_w_candidate_is_visual_contributor_proved": False,
            "candidate_is_third_person_camera_geometry": True,
            "malformed_exterior_repaired": False,
            "clear_or_fog_state_is_timing_variable": True,
        },
        "next_gate": {
            "work_package": "WP-984",
            "scope": (
                "audit the ordinary perspective model-view/projection convention "
                "at the OSG-to-RSX boundary with CPU anchors and native vertex "
                "outputs before another suppression experiment"
            ),
            "behavior_change": False,
        },
        "linked_elf_imports": imports,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }
    output = args.output or (
        args.guard_evidence / "post-door-all-negative-w-guard-verification.json"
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
