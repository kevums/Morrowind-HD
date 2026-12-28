#!/usr/bin/env python3
"""Verify WP1132/WP1133 terrain-blend layer isolation and visual safety."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT / "reports/runtime/wp1131-base-morrowind-first-terrain-blend-rpcs3-0001"
FULL = ROOT / "reports/runtime/wp1132-base-morrowind-complete-terrain-blends-rpcs3-0001"
SECOND = ROOT / "reports/runtime/wp1133-base-morrowind-second-terrain-blend-census-rpcs3-0001"
FULL_STAGE = ROOT / "artifacts/diagnostics/wp1132-owned-base-morrowind-complete-terrain-blends-rpcs3-v1"
SECOND_STAGE = ROOT / "artifacts/diagnostics/wp1133-owned-base-morrowind-second-terrain-blend-census-rpcs3-v1"
REPORT = ROOT / "reports/renderer/wp1133-terrain-blend-layer-isolation.json"

CENSUS = re.compile(
    r"OPENMW_PS3_WP967_ENVIRONMENT_CENSUS .*?terrain_base_leaves=(\d+).*?"
    r"terrain_base_submitted=(\d+).*?terrain_blend_leaves=(\d+) "
    r"terrain_blend_rejected=(\d+) terrain_blend_emitted=(\d+) "
    r"terrain_blend_resource_visited=(\d+) terrain_blend_submitted=(\d+) "
    r"terrain_blend_last=(\d+)"
)
READBACK = re.compile(
    r"OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured .*?"
    r"nonblack=(\d+).*?world_nonblack=(\d+).*?image_hash=([0-9a-f]{16})"
)


def last_match(pattern: re.Pattern[str], text: str) -> tuple[int | str, ...]:
    matches = list(pattern.finditer(text))
    if not matches:
        raise ValueError(f"missing pattern: {pattern.pattern}")
    return tuple(
        int(value) if value.isdecimal() else value for value in matches[-1].groups()
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame_metrics(path: Path) -> dict[str, int | str]:
    data = path.read_bytes()
    magic, dimensions, maximum, pixels = data.split(b"\n", 3)
    width, height = (int(value) for value in dimensions.split())
    if magic != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    nonblack = 0
    world_nonblack = 0
    pale = 0
    lower_pale = 0
    sky_streak_pixels = 0
    for offset in range(0, len(pixels), 3):
        r, g, b = pixels[offset : offset + 3]
        pixel = offset // 3
        x = pixel % width
        y = pixel // width
        if r + g + b > 16:
            nonblack += 1
            if y < height * 3 // 4:
                world_nonblack += 1
        if r >= 235 and g >= 225 and b >= 215:
            pale += 1
            if y >= height // 2:
                lower_pale += 1
        if 820 <= x < 940 and 120 <= y < 140 and max(r, g, b) - min(r, g, b) >= 100:
            sky_streak_pixels += 1
    return {
        "sha256": sha256(path),
        "nonblack": nonblack,
        "world_nonblack": world_nonblack,
        "pale": pale,
        "lower_pale": lower_pale,
        "saturated_sky_streak_pixels": sky_streak_pixels,
    }


def load_run(path: Path) -> tuple[dict[str, object], str, tuple[int | str, ...], dict[str, int | str]]:
    result = json.loads((path / "result.json").read_text(encoding="utf-8"))
    tty = (path / "TTY.log").read_text(encoding="utf-8", errors="replace")
    census = last_match(CENSUS, tty)
    frame = frame_metrics(path / "guest-door-transition-frame.ppm")
    readback = last_match(
        READBACK, (path / "guest-door-transition-readback.txt").read_text()
    )
    if readback[:2] != (frame["nonblack"], frame["world_nonblack"]):
        raise ValueError(f"late readback does not match PPM: {path}")
    return result, tty, census, frame


def main() -> int:
    first_result, first_tty, first_census, first_frame = load_run(FIRST)
    full_result, full_tty, full_census, full_frame = load_run(FULL)
    second_result, second_tty, second_census, second_frame = load_run(SECOND)
    full_stage = json.loads((FULL_STAGE / "result.json").read_text(encoding="utf-8"))
    second_stage = json.loads((SECOND_STAGE / "result.json").read_text(encoding="utf-8"))
    deep_trace = (SECOND / "guest-terrain-blend-deep-census.txt").read_text()
    exact_eboot = "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d"

    checks = {
        "all_runs_use_same_executable": first_result["eboot_sha256"]
        == full_result["eboot_sha256"]
        == second_result["eboot_sha256"]
        == exact_eboot,
        "full_candidate_adds_second_and_third_only": full_stage["only_payload_changes_from_wp1131"]
        == [
            "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled",
            "USRDIR/openmw/wp978-terrain-blend-third-layer.enabled",
        ],
        "isolation_candidate_adds_second_and_census_only": second_stage["only_payload_changes_from_wp1131"]
        == [
            "USRDIR/openmw/wp976-terrain-blend-second-layer.enabled",
            "USRDIR/openmw/wp977-terrain-blend-deep-census.enabled",
        ],
        "base_terrain_preserved": first_census[:2]
        == full_census[:2]
        == second_census[:2]
        == (31, 31),
        "first_layer_baseline_is_31_of_77": first_census[2:] == (77, 46, 31, 31, 31, 20),
        "second_layer_reaches_54_of_77": second_census[2:] == (77, 23, 54, 54, 54, 20),
        "third_layer_reaches_68_of_77": full_census[2:] == (77, 9, 68, 68, 68, 20),
        "second_layer_increment_is_23": second_census[6] - first_census[6] == 23,
        "third_layer_increment_is_14": full_census[6] - second_census[6] == 14,
        "nine_fourth_or_deeper_leaves_remain": full_census[3] == 9,
        "deep_census_observes_layer_three": "layer_ordinal=3" in deep_trace,
        "deep_census_observes_layer_four": "layer_ordinal=4" in deep_trace,
        "second_only_has_no_saturated_sky_streak": second_frame["saturated_sky_streak_pixels"] == 0,
        "first_only_has_no_saturated_sky_streak": first_frame["saturated_sky_streak_pixels"] == 0,
        "third_layer_candidate_has_saturated_sky_streak": full_frame["saturated_sky_streak_pixels"] == 128,
        "full_candidate_visual_regression_rejected": full_frame["saturated_sky_streak_pixels"]
        > second_frame["saturated_sky_streak_pixels"],
        "second_only_late_frame_populated": second_frame["nonblack"] == 920837
        and second_frame["world_nonblack"] == 690712,
        "second_only_has_no_fatal_or_allocation_failure": second_result["fatal_lines"] == 0
        and second_result["cell_enomem_lines"] == 0
        and second_result["wp1055_std_bad_alloc_count"] == 0,
        "second_only_cadence_not_regressed": second_result["wp1055_sim_fps_average"]
        >= first_result["wp1055_sim_fps_average"],
        "ordinary_new_game_and_cabin_preserved": second_result["new_game_start_observed"]
        and second_result["cell_activation_observed"]
        and second_result["native_world_present_world_draws"] == 469,
        "claim_boundary_preserved": not second_stage["physical_ps3_evidence"]
        and not second_stage["single_player_start_to_visible_world_gate_complete"]
        and not second_stage["tes3mp_start_to_visible_world_gate_complete"],
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1133",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "same_executable_ab": True,
        "physical_ps3_evidence": False,
        "first_layer_control": {
            "evidence": str(FIRST.relative_to(ROOT)),
            "terrain_blend_submitted": first_census[6],
            "terrain_blend_rejected": first_census[3],
            "simulation_fps_average": first_result["wp1055_sim_fps_average"],
            "frame": first_frame,
        },
        "second_layer_candidate": {
            "evidence": str(SECOND.relative_to(ROOT)),
            "terrain_blend_submitted": second_census[6],
            "terrain_blend_rejected": second_census[3],
            "simulation_fps_average": second_result["wp1055_sim_fps_average"],
            "frame": second_frame,
            "decision": "promote",
        },
        "third_layer_candidate": {
            "evidence": str(FULL.relative_to(ROOT)),
            "terrain_blend_submitted": full_census[6],
            "terrain_blend_rejected": full_census[3],
            "simulation_fps_average": full_result["wp1055_sim_fps_average"],
            "frame": full_frame,
            "decision": "reject due to two 64-pixel saturated horizontal sky streaks",
        },
        "deep_census": {
            "layer_three_observed": True,
            "layer_four_observed": True,
            "remaining_after_third": 9,
            "remaining_classification": "fourth-or-deeper",
        },
        "decision": "retain first and second layers; keep third and deeper layers fail-closed pending exact rogue-streak ownership",
        "remaining_gaps": [
            "classify the exact third-layer draw or state that creates the two saturated sky streaks",
            "nine fourth-or-deeper terrain-blend leaves remain fail-closed",
            "pale horizon remains a missing-surface/sky problem, not a blend-layer problem",
            "native sky route still reports zero leaves",
            "physical single-player and separate TES3MP start-to-visible-world gates remain open",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1133_TERRAIN_BLEND_ISOLATION passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"second={second_census[6]}/{second_census[2]} third={full_census[6]}/{full_census[2]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
