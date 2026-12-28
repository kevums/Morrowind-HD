#!/usr/bin/env python3
"""Verify the same-EBOOT WP1130 promotion from 3072 to 4096 view distance."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL_RUN = ROOT / "reports/runtime/wp1129-base-morrowind-compressed-mips-rpcs3-0007"
CANDIDATE_RUN = (
    ROOT
    / "reports/runtime/"
    "wp1130-base-morrowind-compressed-view-distance-4096-rpcs3-0001"
)
CANDIDATE_STAGE = (
    ROOT
    / "artifacts/diagnostics/"
    "wp1130-owned-base-morrowind-compressed-view-distance-4096-rpcs3-v1"
)
DEFAULT_OUTPUT = ROOT / "reports/renderer/wp1130-compressed-view-distance-4096.json"
EBOOT_SHA256 = "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d"
MEMORY_FLOOR = 8 * 1024 * 1024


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


def is_pale(red: int, green: int, blue: int) -> bool:
    return (
        red >= 220
        and green >= 210
        and blue >= 195
        and max(red, green, blue) - min(red, green, blue) <= 45
    )


def pale_pixels(pixels: bytes, width: int, first_row: int = 0) -> int:
    first = first_row * width * 3
    return sum(
        is_pale(*pixels[offset : offset + 3])
        for offset in range(first, len(pixels), 3)
    )


def changed_pixels(left: bytes, right: bytes) -> int:
    return sum(
        left[offset : offset + 3] != right[offset : offset + 3]
        for offset in range(0, len(left), 3)
    )


def last_readback(tty: str) -> dict[str, int]:
    pattern = re.compile(
        r"OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured "
        r"width=(?P<width>\d+) height=(?P<height>\d+).*?"
        r"nonblack=(?P<nonblack>\d+).*?world_nonblack=(?P<world_nonblack>\d+).*?"
        r"depth_different=(?P<depth_different>\d+)"
    )
    matches = list(pattern.finditer(tty))
    if len(matches) < 2:
        raise ValueError("expected transition and exterior readbacks")
    return {key: int(value) for key, value in matches[-1].groupdict().items()}


def capture_residency(tty: str) -> dict[str, int]:
    readback_position = tty.rfind("OPENMW_PS3_NATIVE_WORLD_READBACK schema=2")
    pattern = re.compile(
        r"OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .*?"
        r"residents=(?P<residents>\d+).*?memory_blocked=(?P<memory_blocked>\d+).*?"
        r"after_available=(?P<available>\d+)"
    )
    matches = list(pattern.finditer(tty[:readback_position]))
    if not matches:
        raise ValueError("capture residency update missing")
    return {key: int(value) for key, value in matches[-1].groupdict().items()}


def terminal_available(tty: str) -> int:
    match = re.search(
        r"OPENMW_PS3_INTERIOR_TRANSITION_RECLAIM schema=1 "
        r"destination=Seyda Neen, Census and Excise Office .*?"
        r"after_available=(\d+)",
        tty,
    )
    if match is None:
        raise ValueError("terminal office memory census missing")
    return int(match.group(1))


def cabin_texture_bytes(tty: str) -> int:
    match = re.search(
        r"OPENMW_PS3_EXTERIOR_NATIVE_RESOURCE_CLEAR schema=1 .*?"
        r"texture_native_bytes=(\d+)",
        tty,
    )
    if match is None:
        raise ValueError("cabin native resource census missing")
    return int(match.group(1))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    stage = load_json(CANDIDATE_STAGE / "result.json")
    control_result = load_json(CONTROL_RUN / "result.json")
    candidate_result = load_json(CANDIDATE_RUN / "result.json")
    control_tty = (CONTROL_RUN / "TTY.log").read_text(encoding="utf-8", errors="replace")
    candidate_tty = (CANDIDATE_RUN / "TTY.log").read_text(
        encoding="utf-8", errors="replace"
    )
    source = (ROOT / "tools/stage_owned_goty_native_world_rpcs3_wp805.py").read_text(
        encoding="utf-8"
    )

    control_width, control_height, control_pixels = read_ppm(
        CONTROL_RUN / "guest-door-transition-frame.ppm"
    )
    candidate_width, candidate_height, candidate_pixels = read_ppm(
        CANDIDATE_RUN / "guest-door-transition-frame.ppm"
    )
    control_pale = pale_pixels(control_pixels, control_width)
    candidate_pale = pale_pixels(candidate_pixels, candidate_width)
    control_lower_pale = pale_pixels(control_pixels, control_width, control_height // 2)
    candidate_lower_pale = pale_pixels(
        candidate_pixels, candidate_width, candidate_height // 2
    )
    changed = changed_pixels(control_pixels, candidate_pixels)
    control_readback = last_readback(control_tty)
    candidate_readback = last_readback(candidate_tty)
    control_capture = capture_residency(control_tty)
    candidate_capture = capture_residency(candidate_tty)
    control_terminal = terminal_available(control_tty)
    candidate_terminal = terminal_available(candidate_tty)
    control_cabin_texture_bytes = cabin_texture_bytes(control_tty)
    candidate_cabin_texture_bytes = cabin_texture_bytes(candidate_tty)

    route_keys = (
        "engine_loop_observed",
        "new_game_start_observed",
        "interior_change_observed",
        "cell_activation_observed",
        "native_world_active_observed",
    )
    checks = {
        "future_ps3_default_is_4096": "viewing distance = 4096" in source,
        "candidate_stage_is_wp1130_4096": (
            stage.get("work_package") == "WP-1130"
            and stage.get("control_viewing_distance") == 3072
            and stage.get("candidate_viewing_distance") == 4096
        ),
        "same_compressed_eboot": (
            control_result.get("eboot_sha256")
            == candidate_result.get("eboot_sha256")
            == stage.get("eboot_sha256")
            == EBOOT_SHA256
        ),
        "both_routes_reach_exterior": all(
            result.get(key) is True
            for result in (control_result, candidate_result)
            for key in route_keys
        ),
        "both_runs_have_no_runtime_failure": all(
            result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
            and result.get("wp1055_std_bad_alloc_count") == 0
            for result in (control_result, candidate_result)
        ),
        "both_runs_hold_at_least_30_sim_fps": min(
            control_result.get("wp1055_sim_fps_average", 0),
            candidate_result.get("wp1055_sim_fps_average", 0),
        )
        >= 30,
        "candidate_performance_not_lower": (
            candidate_result.get("wp1055_sim_fps_average", 0)
            >= control_result.get("wp1055_sim_fps_average", 0) - 1.0
        ),
        "both_frames_are_720p": (
            (control_width, control_height)
            == (candidate_width, candidate_height)
            == (1280, 720)
        ),
        "candidate_materially_changes_frame": changed >= 400_000,
        "candidate_reduces_total_pale_pixels": control_pale - candidate_pale >= 10_000,
        "candidate_reduces_lower_frame_pale_pixels": (
            control_lower_pale - candidate_lower_pale >= 5_000
        ),
        "candidate_capture_preserves_memory_floor": (
            candidate_capture["available"] >= MEMORY_FLOOR
            and candidate_capture["memory_blocked"] == 0
        ),
        "candidate_capture_memory_not_worse": (
            candidate_capture["available"] >= control_capture["available"]
        ),
        "candidate_terminal_memory_within_allocator_noise": (
            candidate_terminal + 512 * 1024 >= control_terminal
        ),
        "both_cabin_bins_submit_all_leaves": all(
            "leaves=469 rejected=0 draws=469" in tty
            and "resource_visited=469 submitted=469" in tty
            for tty in (control_tty, candidate_tty)
        ),
        "both_exterior_frames_are_populated": all(
            readback["nonblack"] >= 900_000
            and readback["world_nonblack"] >= 690_000
            for readback in (control_readback, candidate_readback)
        ),
        "compressed_cabin_texture_residency_preserved": max(
            control_cabin_texture_bytes, candidate_cabin_texture_bytes
        )
        < 2 * 1024 * 1024,
        "no_ui_or_compressed_upload_rejection": all(
            "Native UI packet rejected" not in tty
            and "OPENMW_PS3_WP1129_TEXTURE_UPLOAD_REJECT" not in tty
            for tty in (control_tty, candidate_tty)
        ),
        "target_tree_submits_without_rejection": (
            candidate_tty.count("OPENMW_PS3_WP1128_TARGET_TREE_INSERT") == 1
            and candidate_tty.count("OPENMW_PS3_WP1128_TARGET_TREE_SUBMISSION") == 512
            and "OPENMW_PS3_WP1128_TARGET_TREE_REJECTION" not in candidate_tty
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
    }
    passed = all(checks.values())
    report = {
        "schema_version": 1,
        "work_package": "WP-1130",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "control_3072": {
            "evidence": str(CONTROL_RUN.relative_to(ROOT)),
            "eboot_sha256": control_result["eboot_sha256"],
            "frame_sha256": sha256(CONTROL_RUN / "guest-door-transition-frame.ppm"),
            "pale_pixels": control_pale,
            "lower_frame_pale_pixels": control_lower_pale,
            "capture_available_bytes": control_capture["available"],
            "capture_residents": control_capture["residents"],
            "terminal_available_bytes": control_terminal,
            "simulation_fps_average": control_result["wp1055_sim_fps_average"],
            "exterior_nonblack_pixels": control_readback["nonblack"],
            "exterior_world_nonblack_pixels": control_readback["world_nonblack"],
            "cabin_texture_native_bytes": control_cabin_texture_bytes,
        },
        "accepted_4096": {
            "evidence": str(CANDIDATE_RUN.relative_to(ROOT)),
            "eboot_sha256": candidate_result["eboot_sha256"],
            "frame_sha256": sha256(CANDIDATE_RUN / "guest-door-transition-frame.ppm"),
            "pale_pixels": candidate_pale,
            "lower_frame_pale_pixels": candidate_lower_pale,
            "changed_pixels_from_control": changed,
            "capture_available_bytes": candidate_capture["available"],
            "capture_residents": candidate_capture["residents"],
            "terminal_available_bytes": candidate_terminal,
            "simulation_fps_average": candidate_result["wp1055_sim_fps_average"],
            "exterior_nonblack_pixels": candidate_readback["nonblack"],
            "exterior_world_nonblack_pixels": candidate_readback["world_nonblack"],
            "cabin_texture_native_bytes": candidate_cabin_texture_bytes,
            "visual_observation": "connected marsh tree trunk and branches replace far-plane fragments; bright lower-ground cutoff streaks are absent",
        },
        "promotion": {
            "future_ps3_viewing_distance": 4096,
            "hardware_package_created": False,
            "hardware_test_requested": False,
        },
        "remaining_gaps": [
            "pale horizon beyond the 4096-unit far plane",
            "77 terrain-blend leaves remain rejected in the panorama",
            "current panorama has no native sky-bin leaves",
            "single-player start-to-visible-world physical hardware gate",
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
        f"WP1130_VIEW_DISTANCE_VERIFY passed={int(passed)} "
        f"checks={sum(checks.values())}/{len(checks)} changed={changed} "
        f"pale={control_pale}->{candidate_pale} "
        f"lower_pale={control_lower_pale}->{candidate_lower_pale}"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
