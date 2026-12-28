#!/usr/bin/env python3
"""Verify the WP1131 first native terrain-blend RPCS3 A/B."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "reports/runtime/wp1130-base-morrowind-compressed-view-distance-4096-rpcs3-0001"
CANDIDATE = ROOT / "reports/runtime/wp1131-base-morrowind-first-terrain-blend-rpcs3-0001"
STAGE = ROOT / "artifacts/diagnostics/wp1131-owned-base-morrowind-first-terrain-blend-rpcs3-v1"
REPORT = ROOT / "reports/renderer/wp1131-first-native-terrain-blend.json"

CONTROL_CENSUS = re.compile(
    r"OPENMW_PS3_WP967_ENVIRONMENT_CENSUS .*?"
    r"terrain_base_leaves=(\d+).*?terrain_base_submitted=(\d+).*?"
    r"terrain_blend_leaves=(\d+) terrain_blend_rejected=(\d+) "
    r"terrain_blend_emitted=(\d+) terrain_blend_resource_visited=(\d+) "
    r"terrain_blend_submitted=(\d+) terrain_blend_last=(\d+)"
)
RESOURCE = re.compile(
    r"OPENMW_PS3_WP970_TERRAIN_BLEND_RESOURCE .*?leaves=(\d+) "
    r"bridge_rejected=(\d+) emitted=(\d+).*?resource_visited=(\d+) "
    r"resource_submitted=(\d+) base_submitted=(\d+) last_resource=(\d+)"
)
READBACK = re.compile(
    r"OPENMW_PS3_NATIVE_WORLD_READBACK schema=2 status=captured .*?"
    r"nonblack=(\d+).*?world_nonblack=(\d+).*?image_hash=([0-9a-f]{16})"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def last_match(pattern: re.Pattern[str], text: str) -> tuple[int | str, ...]:
    matches = list(pattern.finditer(text))
    if not matches:
        raise ValueError(f"missing evidence pattern: {pattern.pattern}")
    values: list[int | str] = []
    for value in matches[-1].groups():
        values.append(int(value) if value.isdecimal() else value)
    return tuple(values)


def ppm_metrics(path: Path) -> dict[str, int | str]:
    data = path.read_bytes()
    header, width_height, maximum, pixels = data.split(b"\n", 3)
    width, height = (int(value) for value in width_height.split())
    if header != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    nonblack = 0
    world_nonblack = 0
    pale = 0
    lower_pale = 0
    world_height = height * 3 // 4
    for offset in range(0, len(pixels), 3):
        r, g, b = pixels[offset : offset + 3]
        pixel = offset // 3
        y = pixel // width
        if r + g + b > 16:
            nonblack += 1
            if y < world_height:
                world_nonblack += 1
        if r >= 235 and g >= 225 and b >= 215:
            pale += 1
            if y >= height // 2:
                lower_pale += 1
    return {
        "sha256": sha256(path),
        "width": width,
        "height": height,
        "nonblack": nonblack,
        "world_nonblack": world_nonblack,
        "pale": pale,
        "lower_pale": lower_pale,
    }


def main() -> int:
    stage = json.loads((STAGE / "result.json").read_text(encoding="utf-8"))
    control_result = json.loads((CONTROL / "result.json").read_text(encoding="utf-8"))
    candidate_result = json.loads((CANDIDATE / "result.json").read_text(encoding="utf-8"))
    control_tty = (CONTROL / "TTY.log").read_text(encoding="utf-8", errors="replace")
    candidate_tty = (CANDIDATE / "TTY.log").read_text(encoding="utf-8", errors="replace")
    control_census = last_match(CONTROL_CENSUS, control_tty)
    candidate_census = last_match(CONTROL_CENSUS, candidate_tty)
    candidate_resource = last_match(RESOURCE, candidate_tty)
    control_frame = ppm_metrics(CONTROL / "guest-door-transition-frame.ppm")
    candidate_frame = ppm_metrics(CANDIDATE / "guest-door-transition-frame.ppm")
    control_readback = last_match(
        READBACK, (CONTROL / "guest-door-transition-readback.txt").read_text()
    )
    candidate_readback = last_match(
        READBACK, (CANDIDATE / "guest-door-transition-readback.txt").read_text()
    )

    checks = {
        "stage_adds_only_first_blend_marker": stage["only_payload_changes_from_wp1130"]
        == ["USRDIR/openmw/wp970-terrain-blend-native.enabled"],
        "same_eboot_as_wp1130": candidate_result["eboot_sha256"]
        == control_result["eboot_sha256"]
        == "33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d",
        "same_4096_view_distance": stage["candidate_viewing_distance"] == 4096,
        "compressed_residency_retained": stage["compressed_texture_residency_enabled"],
        "first_layer_config_enabled": "OPENMW_PS3_WP970_TERRAIN_BLEND_NATIVE_CONFIG schema=1 enabled=1"
        in candidate_tty,
        "deeper_layers_remain_disabled": "OPENMW_PS3_WP976_TERRAIN_BLEND_SECOND_LAYER_CONFIG schema=1 enabled=0"
        in candidate_tty
        and "OPENMW_PS3_WP978_TERRAIN_BLEND_THIRD_LAYER_CONFIG schema=1 enabled=0"
        in candidate_tty,
        "control_rejects_all_blend_leaves": control_census[2:] == (77, 77, 0, 0, 0, 20),
        "candidate_accepts_31_first_layers": candidate_census[2:] == (77, 46, 31, 31, 31, 20),
        "resource_contract_matches_census": candidate_resource == (77, 46, 31, 31, 31, 31, 0),
        "terrain_base_count_preserved": control_census[:2] == candidate_census[:2] == (31, 31),
        "candidate_reaches_new_game": candidate_result["new_game_start_observed"],
        "candidate_reaches_exterior": candidate_result["cell_activation_observed"],
        "cabin_world_draw_count_preserved": candidate_result["native_world_present_world_draws"] == 469,
        "no_fatal_or_allocation_error": candidate_result["fatal_lines"] == 0
        and candidate_result["cell_enomem_lines"] == 0
        and candidate_result["wp1055_std_bad_alloc_count"] == 0,
        "late_candidate_frame_is_populated": candidate_frame["nonblack"] == 920867
        and candidate_frame["world_nonblack"] == 690724,
        "late_readback_matches_ppm": candidate_readback[:2]
        == (candidate_frame["nonblack"], candidate_frame["world_nonblack"]),
        "control_readback_matches_ppm": control_readback[:2]
        == (control_frame["nonblack"], control_frame["world_nonblack"]),
        "candidate_frame_differs_from_control": candidate_frame["sha256"]
        != control_frame["sha256"],
        "simulation_fps_not_regressed": candidate_result["wp1055_sim_fps_average"]
        >= control_result["wp1055_sim_fps_average"],
        "claim_boundary_preserved": not stage["physical_ps3_evidence"]
        and not stage["physical_hardware_target"]
        and not stage["single_player_start_to_visible_world_gate_complete"]
        and not stage["tes3mp_start_to_visible_world_gate_complete"],
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1131",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "same_executable_ab": True,
        "physical_ps3_evidence": False,
        "control": {
            "evidence": str(CONTROL.relative_to(ROOT)),
            "terrain_blend_leaves": control_census[2],
            "terrain_blend_submitted": control_census[6],
            "simulation_fps_average": control_result["wp1055_sim_fps_average"],
            "frame": control_frame,
        },
        "candidate": {
            "evidence": str(CANDIDATE.relative_to(ROOT)),
            "terrain_blend_leaves": candidate_census[2],
            "terrain_blend_rejected": candidate_census[3],
            "terrain_blend_submitted": candidate_census[6],
            "simulation_fps_average": candidate_result["wp1055_sim_fps_average"],
            "frame": candidate_frame,
        },
        "decision": "retain the first reviewed terrain-blend layer and test the remaining deeper layers cumulatively",
        "remaining_gaps": [
            "46 second/third terrain-blend leaves remain rejected",
            "the pale far horizon is unchanged because blend passes only shade existing terrain",
            "sky native route still reports zero leaves",
            "physical single-player start-to-visible-world remains unproven",
            "TES3MP start-to-visible-world remains a separate parked gate",
        ],
        "runner_note": "The inherited runner latches the first cabin readback and times out; the WP961 late door-transition readback is the steady exterior panorama.",
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1131_TERRAIN_BLEND_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"submitted={candidate_census[6]}/{candidate_census[2]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
