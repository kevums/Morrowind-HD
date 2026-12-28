#!/usr/bin/env python3
"""Verify the WP1128 PS3 view-distance diagnosis and 3072-unit promotion."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL_RUN = ROOT / "reports/runtime/wp1128-base-morrowind-tree-native-submission-v2-rpcs3-0002"
TRACE_RUN = ROOT / "reports/runtime/wp1128-base-morrowind-tree-clip-census-v3-rpcs3-0003"
CANDIDATE_RUN = ROOT / "reports/runtime/wp1128-base-morrowind-view-distance-3072-v5-rpcs3-0005"
REJECTED_RUN = ROOT / "reports/runtime/wp1128-base-morrowind-view-distance-4096-v4-rpcs3-0004"
CANDIDATE_STAGE = ROOT / "artifacts/diagnostics/wp1128-owned-base-morrowind-tree-native-submission-rpcs3-v5"
CONTROL_AUDIT = ROOT / "reports/renderer/wp1128-view-distance-2048-control-residency-audit.json"
CANDIDATE_AUDIT = ROOT / "reports/renderer/wp1128-view-distance-3072-residency-audit.json"
REJECTED_AUDIT = ROOT / "reports/renderer/wp1128-view-distance-4096-residency-audit.json"
DEFAULT_OUTPUT = ROOT / "reports/renderer/wp1128-view-distance-3072.json"
EBOOT_SHA256 = "a8572b84a57912f174525cc7464d67feada19621292234426912efffb9d98f52"


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    magic, size, maximum, pixels = data.split(b"\n", 3)
    if magic != b"P6" or maximum != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = map(int, size.split())
    if len(pixels) != width * height * 3:
        raise ValueError(f"truncated PPM: {path}")
    return width, height, pixels


def pale_pixels(pixels: bytes) -> int:
    count = 0
    for offset in range(0, len(pixels), 3):
        red, green, blue = pixels[offset : offset + 3]
        if (
            red >= 220
            and green >= 210
            and blue >= 195
            and max(red, green, blue) - min(red, green, blue) <= 45
        ):
            count += 1
    return count


def changed_pixels(left: bytes, right: bytes) -> int:
    return sum(
        left[offset : offset + 3] != right[offset : offset + 3]
        for offset in range(0, len(left), 3)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    stage = load_json(CANDIDATE_STAGE / "result.json")
    control_result = load_json(CONTROL_RUN / "result.json")
    trace_result = load_json(TRACE_RUN / "result.json")
    candidate_result = load_json(CANDIDATE_RUN / "result.json")
    rejected_result = load_json(REJECTED_RUN / "result.json")
    control_audit = load_json(CONTROL_AUDIT)
    candidate_audit = load_json(CANDIDATE_AUDIT)
    rejected_audit = load_json(REJECTED_AUDIT)
    source = (ROOT / "tools/stage_owned_goty_native_world_rpcs3_wp805.py").read_text(
        encoding="utf-8"
    )
    trace_tty = (TRACE_RUN / "TTY.log").read_text(encoding="utf-8", errors="replace")

    control_width, control_height, control_pixels = read_ppm(
        CONTROL_RUN / "guest-door-transition-frame.ppm"
    )
    candidate_width, candidate_height, candidate_pixels = read_ppm(
        CANDIDATE_RUN / "guest-door-transition-frame.ppm"
    )
    rejected_width, rejected_height, rejected_pixels = read_ppm(
        REJECTED_RUN / "guest-door-transition-frame.ppm"
    )
    control_pale = pale_pixels(control_pixels)
    candidate_pale = pale_pixels(candidate_pixels)
    rejected_pale = pale_pixels(rejected_pixels)
    candidate_changed = changed_pixels(control_pixels, candidate_pixels)
    rejected_changed = changed_pixels(control_pixels, rejected_pixels)

    candidate_capture = candidate_audit["capture_residency_update"]
    candidate_terminal = candidate_audit["terminal_residency_update"]
    control_terminal = control_audit["terminal_residency_update"]
    rejected_capture = rejected_audit["capture_residency_update"]
    checks = {
        "future_ps3_default_is_3072": "viewing distance = 3072" in source,
        "candidate_stage_is_wp1128_3072": (
            stage.get("work_package") == "WP-1128"
            and stage.get("candidate_viewing_distance") == 3072
            and stage.get("control_viewing_distance") == 2048
        ),
        "candidate_reuses_exact_trace_eboot": stage.get("eboot_sha256") == EBOOT_SHA256,
        "candidate_route_reached_exterior": all(
            candidate_result.get(key) is True
            for key in (
                "engine_loop_observed",
                "new_game_start_observed",
                "interior_change_observed",
                "cell_activation_observed",
                "native_world_active_observed",
            )
        ),
        "candidate_has_no_runtime_failure": (
            candidate_result.get("fatal_lines") == 0
            and candidate_result.get("cell_enomem_lines") == 0
            and candidate_result.get("wp1055_std_bad_alloc_count") == 0
        ),
        "candidate_sim_fps_at_least_30": candidate_result.get("wp1055_sim_fps_average", 0) >= 30,
        "control_has_no_runtime_failure": (
            control_result.get("fatal_lines") == 0
            and control_result.get("cell_enomem_lines") == 0
            and control_result.get("wp1055_std_bad_alloc_count") == 0
        ),
        "target_inserted_once": trace_tty.count("OPENMW_PS3_WP1128_TARGET_TREE_INSERT") == 1,
        "target_never_rejected": "OPENMW_PS3_WP1128_TARGET_TREE_REJECTION" not in trace_tty,
        "target_native_submission_traced": trace_tty.count(
            "OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION"
        ) == 512,
        "target_clip_census_proves_zero_inside_at_2048": (
            "mesh=0x44c56d80" in trace_tty
            and "mesh=0x48b2e440" in trace_tty
            and trace_tty.count("inside_clip=0 submitted=1") >= 2
        ),
        "all_frames_are_720p": (
            (control_width, control_height)
            == (candidate_width, candidate_height)
            == (rejected_width, rejected_height)
            == (1280, 720)
        ),
        "candidate_materially_changes_frame": candidate_changed >= 400_000,
        "candidate_reduces_pale_band": control_pale - candidate_pale >= 40_000,
        "candidate_capture_preserves_memory_floor": (
            candidate_capture["after_available_bytes"]
            >= candidate_capture["activation_memory_floor_bytes"]
            and candidate_capture["memory_blocked"] is False
        ),
        "candidate_capture_residency_complete": (
            candidate_audit["missing_near_reference_count"] == 0
            and candidate_audit["far_visible_audit"]["in_view_missing_reference_count"] == 0
            and candidate_audit["logged_capture_resident_count"] == 189
        ),
        "candidate_terminal_no_worse_than_control": (
            candidate_terminal["after_available_bytes"]
            >= control_terminal["after_available_bytes"]
        ),
        "4096_rejected_for_lower_capture_headroom": (
            rejected_pale < candidate_pale
            and rejected_changed > candidate_changed
            and rejected_capture["after_available_bytes"]
            < candidate_capture["after_available_bytes"]
        ),
        "claim_boundaries_remain_open": all(
            stage.get(key) is False
            for key in (
                "broad_world_complete",
                "single_player_start_to_visible_world_gate_complete",
                "tes3mp_start_to_visible_world_gate_complete",
                "physical_ps3_evidence",
            )
        ),
        "all_runs_are_rpc3_only": all(
            result.get("physical_ps3_evidence") is False
            for result in (control_result, trace_result, candidate_result, rejected_result)
        ),
    }
    passed = all(checks.values())
    report = {
        "schema_version": 1,
        "work_package": "WP-1128",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "diagnosis": {
            "grey_screen_is_boot_failure": False,
            "codex_reset_corruption_observed": False,
            "root_cause": "2048-unit PS3 viewing distance couples fog end and projection far plane, hiding or clipping already-resident scenery",
            "target_insertions": 1,
            "target_rejections": 0,
            "target_submission_events": 512,
        },
        "control_2048": {
            "evidence": str(CONTROL_RUN.relative_to(ROOT)),
            "sim_fps_average": control_result["wp1055_sim_fps_average"],
            "pale_pixels": control_pale,
            "frame_sha256": sha256(CONTROL_RUN / "guest-door-transition-frame.ppm"),
            "capture_available_bytes": control_audit["capture_residency_update"][
                "after_available_bytes"
            ],
            "terminal_available_bytes": control_terminal["after_available_bytes"],
        },
        "accepted_3072": {
            "evidence": str(CANDIDATE_RUN.relative_to(ROOT)),
            "sim_fps_average": candidate_result["wp1055_sim_fps_average"],
            "pale_pixels": candidate_pale,
            "changed_pixels_from_control": candidate_changed,
            "frame_sha256": sha256(CANDIDATE_RUN / "guest-door-transition-frame.ppm"),
            "capture_available_bytes": candidate_capture["after_available_bytes"],
            "terminal_available_bytes": candidate_terminal["after_available_bytes"],
            "capture_residents": candidate_audit["logged_capture_resident_count"],
            "near_missing": candidate_audit["missing_near_reference_count"],
            "far_in_view_missing": candidate_audit["far_visible_audit"][
                "in_view_missing_reference_count"
            ],
        },
        "rejected_4096": {
            "evidence": str(REJECTED_RUN.relative_to(ROOT)),
            "reason": "stronger scenery exposure but lower capture headroom and unresolved canopy/rigging fragmentation",
            "sim_fps_average": rejected_result["wp1055_sim_fps_average"],
            "pale_pixels": rejected_pale,
            "changed_pixels_from_control": rejected_changed,
            "capture_available_bytes": rejected_capture["after_available_bytes"],
        },
        "promotion": {
            "future_ps3_viewing_distance": 3072,
            "hardware_package_created": False,
            "hardware_test_requested": False,
        },
        "remaining_gaps": [
            "pale horizon beyond the bounded far plane",
            "clipped or fragmented distant tree canopy and rigging",
            "single-player start-to-visible-world hardware gate",
            "TES3MP start-to-visible-world gate",
        ],
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1128_VIEW_DISTANCE_VERIFY passed={int(passed)} "
        f"checks={sum(checks.values())}/{len(checks)} "
        f"pale={control_pale}->{candidate_pale} changed={candidate_changed}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
