#!/usr/bin/env python3
"""Verify current town-facing world coverage and removal of old frame slicing."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from verify_owned_base_morrowind_terrain_blend_isolation_wp1133 import (
    CENSUS,
    frame_metrics,
    last_match,
)


ROOT = Path(__file__).resolve().parents[1]
OLD_TOWN = ROOT / "reports/runtime/wp1121-base-morrowind-town-view-control-v1-rpcs3-0002"
CURRENT_MARSH = ROOT / "reports/runtime/wp1135-base-morrowind-third-write-normals-rpcs3-0001"
CURRENT_TOWN = ROOT / "reports/runtime/wp1136-base-morrowind-current-town-view-rpcs3-0001"
STAGE = ROOT / "artifacts/diagnostics/wp1136-owned-base-morrowind-current-town-view-rpcs3-v1"
REPORT = ROOT / "reports/renderer/wp1136-current-town-world-coverage.json"
EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"
VIEW = re.compile(
    r"(?m)^OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW schema=1 "
    r"mode=town-control target_x=-10453\.0 target_y=-71858\.0 "
    r"same_route=1 same_residency=1 ordinary_controller_yaw=1 direct_camera_write=0$"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ppm(path: Path) -> tuple[int, int, bytes]:
    magic, dimensions, maximum, pixels = path.read_bytes().split(b"\n", 3)
    width, height = (int(value) for value in dimensions.split())
    if magic != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    return width, height, pixels


def coverage_metrics(path: Path) -> dict[str, object]:
    width, height, pixels = load_ppm(path)
    rows = [pixels[y * width * 3 : (y + 1) * width * 3] for y in range(height)]
    jumps = []
    for y in range(1, height):
        mean_difference = sum(
            abs(previous - current) for previous, current in zip(rows[y - 1], rows[y])
        ) / (width * 3)
        if mean_difference >= 20.0:
            jumps.append({"row": y, "mean_absolute_difference": round(mean_difference, 3)})
    dominant_blue = 0
    pale = 0
    bottom_dark = 0
    for offset in range(0, len(pixels), 3):
        r, g, b = pixels[offset : offset + 3]
        y = offset // 3 // width
        dominant_blue += (r, g, b) == (117, 160, 215)
        pale += r >= 235 and g >= 225 and b >= 215
        if y >= height * 3 // 4:
            bottom_dark += r + g + b < 192
    return {
        "sha256": sha256(path),
        "width": width,
        "height": height,
        "dominant_flat_blue_pixels": dominant_blue,
        "pale_pixels": pale,
        "bottom_quarter_dark_pixels": bottom_dark,
        "large_horizontal_discontinuities": jumps,
        "large_horizontal_discontinuity_count": len(jumps),
    }


def differing_pixels(left: Path, right: Path) -> int:
    left_width, left_height, left_pixels = load_ppm(left)
    right_width, right_height, right_pixels = load_ppm(right)
    if (left_width, left_height) != (right_width, right_height):
        raise ValueError("frame dimensions differ")
    return sum(
        left_pixels[offset : offset + 3] != right_pixels[offset : offset + 3]
        for offset in range(0, len(left_pixels), 3)
    )


def main() -> int:
    old_frame_path = OLD_TOWN / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    marsh_frame_path = CURRENT_MARSH / "openmw_ps3_wp961_door_transition_frame.ppm"
    town_frame_path = CURRENT_TOWN / "openmw_ps3_wp961_door_transition_frame.ppm"
    old_metrics = coverage_metrics(old_frame_path)
    marsh_metrics = coverage_metrics(marsh_frame_path)
    town_metrics = coverage_metrics(town_frame_path)
    town_frame = frame_metrics(town_frame_path)
    marsh_frame = frame_metrics(marsh_frame_path)
    town_result = json.loads((CURRENT_TOWN / "result.json").read_text(encoding="utf-8-sig"))
    marsh_result = json.loads((CURRENT_MARSH / "result.json").read_text(encoding="utf-8-sig"))
    stage = json.loads((STAGE / "result.json").read_text(encoding="utf-8"))
    tty = (CURRENT_TOWN / "TTY.log").read_text(encoding="utf-8", errors="replace")
    census = last_match(CENSUS, tty)
    current_old_difference = differing_pixels(town_frame_path, old_frame_path)
    current_view_difference = differing_pixels(town_frame_path, marsh_frame_path)
    route_complete = (
        town_result["wp1055_stage_matched"]
        and town_result["renderer_handoff_ready"]
        and town_result["required_content_loaded"]
        and town_result["new_game_start_observed"]
        and town_result["cell_activation_observed"]
        and town_result["native_world_active_observed"]
        and town_result["native_world_present_world_draws"] == 469
        and town_result["native_world_present_geometry_uploads"] == 209
        and town_result["wp1055_complete_count"] == 1
        and town_result["wp1055_failure_count"] == 0
    )
    checks = {
        "same_current_executable": town_result["eboot_sha256"]
        == marsh_result["eboot_sha256"]
        == EBOOT_SHA256,
        "stage_removes_only_marsh_view_sentinel": stage["only_payload_changes_from_wp1135"]
        == [
            {
                "path": "USRDIR/openmw/wp1121-wide-exterior-marsh-view.enabled",
                "change": "removed",
            }
        ],
        "stage_manifest_pinned": sha256(STAGE / "PAYLOAD-SHA256SUMS")
        == "efa47266898afd0059bbe95baac74cd1a34f9a831ed5ea1c734e3b06981b7c19",
        "town_target_exact": len(VIEW.findall(tty)) == 1,
        "write_normals_subset_preserved": tty.count(
            "OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG schema=1 exact=0 write_normals=1 valid=1"
        )
        == 1,
        "terrain_contract_preserved": census == (31, 31, 77, 15, 62, 62, 62, 20),
        "ordinary_single_player_route_complete": route_complete,
        "current_town_frame_hash_pinned": town_metrics["sha256"]
        == "225fe533ca8c5659cf3a290c217bdf64ceb8bb3d380894235ffe05c796cef944",
        "current_town_frame_populated": town_frame["nonblack"] == 920549
        and town_frame["world_nonblack"] == 690315,
        "current_town_has_no_terrain_sky_streak": town_frame[
            "saturated_sky_streak_pixels"
        ]
        == 0,
        "old_town_slice_signature_present": old_metrics[
            "large_horizontal_discontinuity_count"
        ]
        == 6,
        "current_town_slice_signature_removed": town_metrics[
            "large_horizontal_discontinuity_count"
        ]
        == 0,
        "current_town_is_not_marsh_frame": current_view_difference > 800000,
        "current_town_differs_materially_from_old_sliced_frame": current_old_difference
        > 800000,
        "town_replaces_open_marsh_backdrop": town_metrics["dominant_flat_blue_pixels"]
        < marsh_metrics["dominant_flat_blue_pixels"] // 4
        and town_metrics["pale_pixels"] < marsh_metrics["pale_pixels"] // 10,
        "foreground_world_density_preserved": town_metrics["bottom_quarter_dark_pixels"]
        > 220000,
        "no_fatal_or_allocation_failure": town_result["fatal_lines"] == 0
        and town_result["cell_enomem_lines"] == 0
        and town_result["wp1055_std_bad_alloc_count"] == 0,
        "cadence_remains_usable": town_result["wp1055_sim_fps_average"] >= 37.0,
        "claim_boundary_preserved": not stage["physical_ps3_evidence"]
        and not stage["single_player_start_to_visible_world_gate_complete"]
        and not stage["tes3mp_start_to_visible_world_gate_complete"],
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1136",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "same_executable_camera_ab": True,
        "physical_ps3_evidence": False,
        "old_town": {
            "evidence": str(OLD_TOWN.relative_to(ROOT)),
            "metrics": old_metrics,
            "classification": "buildings visible but six severe horizontal frame discontinuities",
        },
        "current_marsh": {
            "evidence": str(CURRENT_MARSH.relative_to(ROOT)),
            "metrics": marsh_metrics,
            "frame": marsh_frame,
        },
        "current_town": {
            "evidence": str(CURRENT_TOWN.relative_to(ROOT)),
            "metrics": town_metrics,
            "frame": town_frame,
            "terrain_census": list(census),
            "simulation_fps_average": town_result["wp1055_sim_fps_average"],
            "visual_inspection": [
                "bridge and dock",
                "multiple complete buildings and walls",
                "doors and platforms",
                "NPC",
                "rope, rocks, foliage, and terrain",
            ],
        },
        "pixel_differences": {
            "current_town_vs_old_town": current_old_difference,
            "current_town_vs_current_marsh": current_view_difference,
        },
        "classification": "current RPCS3 town-facing world is populated and the old horizontal slicing is gone",
        "completion_claimed": False,
        "remaining_gaps": [
            "flat atmosphere lacks the desktop cloud texture and fog gradient",
            "flat-blue openings remain between and behind town structures",
            "360-degree exterior continuity and additional cells are not yet certified",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1136_CURRENT_TOWN_VIEW passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"old_jumps={old_metrics['large_horizontal_discontinuity_count']} "
        f"current_jumps={town_metrics['large_horizontal_discontinuity_count']} "
        f"fps={town_result['wp1055_sim_fps_average']:.3f}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
