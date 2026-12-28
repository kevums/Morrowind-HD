#!/usr/bin/env python3
"""Verify and classify the WP1138 same-EBOOT manual cloud composites."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "reports/runtime/wp1138-cloud-manual-control-v2-rpcs3-0001"
CANDIDATE = ROOT / "reports/runtime/wp1138-cloud-manual-atmosphere-v2-rpcs3-0001"
REJECTED_V1_CONTROL = ROOT / "reports/runtime/wp1138-cloud-manual-control-rpcs3-0003"
REJECTED_V1 = ROOT / "reports/runtime/wp1138-cloud-manual-fog-rpcs3-0001"
CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1138-owned-base-morrowind-cloud-manual-control-rpcs3-v2"
CANDIDATE_STAGE = ROOT / "artifacts/diagnostics/wp1138-owned-base-morrowind-cloud-manual-atmosphere-rpcs3-v2"
REPORT = ROOT / "reports/renderer/wp1138-cloud-manual-composite.json"
FRAME = "openmw_ps3_wp961_door_transition_frame.ppm"
EBOOT_SHA256 = "5a4bc21d01c816d2b06c561c7480e4f97fc7bf6d7d77daf90e47d384fa17f476"
BASE = (117, 160, 215)
ORDINARY_TINTS = ((117, 158, 213), (117, 159, 213), (117, 160, 213))
MANUAL_TINT = (117, 160, 214)
V2_MARKER = (
    "OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE schema=1 enabled=1 "
    "sky_pass=2 surface=x8r8g8b8 hardware_blend=disabled "
    "background=atmosphere_pass0 fog_horizon_fade=preserved "
    "world_depth_occlusion=preserved"
)
V1_MARKER = (
    "OPENMW_PS3_WP1138_CLOUD_MANUAL_COMPOSITE schema=1 enabled=1 "
    "sky_pass=2 surface=x8r8g8b8 hardware_blend=disabled "
    "background=fog_color world_depth_occlusion=preserved"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ppm(path: Path) -> tuple[int, int, bytes]:
    magic, dimensions, maximum, pixels = path.read_bytes().split(b"\n", 3)
    width, height = (int(value) for value in dimensions.split())
    if magic != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    return width, height, pixels


def color_bounds(pixels: bytes, width: int, color: tuple[int, int, int]) -> list[int] | None:
    points = []
    for offset in range(0, len(pixels), 3):
        if tuple(pixels[offset : offset + 3]) == color:
            index = offset // 3
            points.append((index % width, index // width))
    if not points:
        return None
    return [
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    ]


def frame_metrics(path: Path) -> dict[str, object]:
    width, height, pixels = load_ppm(path)
    colors = Counter(
        tuple(pixels[offset : offset + 3]) for offset in range(0, len(pixels), 3)
    )
    ordinary_counts = {str(color): colors[color] for color in ORDINARY_TINTS}
    return {
        "sha256": sha256(path),
        "width": width,
        "height": height,
        "base_atmosphere_pixels": colors[BASE],
        "ordinary_tint_counts": ordinary_counts,
        "ordinary_tint_pixels": sum(ordinary_counts.values()),
        "manual_tint_pixels": colors[MANUAL_TINT],
        "manual_tint_bounds": color_bounds(pixels, width, MANUAL_TINT),
    }


def load_run(directory: Path) -> dict[str, object]:
    return {
        "evidence": str(directory.relative_to(ROOT)),
        "result": json.loads((directory / "result.json").read_text(encoding="utf-8-sig")),
        "tty": (directory / "TTY.log").read_text(encoding="utf-8", errors="replace"),
        "frame": frame_metrics(directory / FRAME),
    }


def main() -> int:
    control = load_run(CONTROL)
    candidate = load_run(CANDIDATE)
    control_stage = json.loads((CONTROL_STAGE / "result.json").read_text(encoding="utf-8"))
    candidate_stage = json.loads((CANDIDATE_STAGE / "result.json").read_text(encoding="utf-8"))
    runs = (control, candidate)
    route_ok = all(
        run["result"]["wp1055_stage_matched"]
        and run["result"]["renderer_handoff_ready"]
        and run["result"]["required_content_loaded"]
        and run["result"]["new_game_start_observed"]
        and run["result"]["cell_activation_observed"]
        and run["result"]["native_world_active_observed"]
        and run["result"]["wp1055_complete_count"] == 1
        and run["result"]["wp1055_failure_count"] == 0
        for run in runs
    )
    checks = {
        "same_current_executable": all(
            run["result"]["eboot_sha256"] == EBOOT_SHA256 for run in runs
        ),
        "same_eboot_stage_pair": (
            control_stage["wp1138_cloud_composite_variant"] == "control"
            and candidate_stage["wp1138_cloud_composite_variant"] == "manual-atmosphere"
            and control_stage["same_eboot_as_wp1138_pair"]
            and candidate_stage["same_eboot_as_wp1138_pair"]
            and not control_stage["wp1138_manual_cloud_composite_enabled"]
            and candidate_stage["wp1138_manual_cloud_composite_enabled"]
        ),
        "stage_payloads_pinned": (
            sha256(CONTROL_STAGE / "PAYLOAD-SHA256SUMS")
            == "093645964254399adeab67f8927278b0b45a3c2251f5aa89fba3ca31b2937909"
            and sha256(CANDIDATE_STAGE / "PAYLOAD-SHA256SUMS")
            == "59eec2927f927fd611a2e80f062d5771dd49a0dc0811cda169e77e6da0d84365"
        ),
        "candidate_adds_only_manual_sentinel": candidate_stage[
            "only_payload_changes_from_wp1135"
        ]
        == [
            {"path": "USRDIR/EBOOT.BIN", "change": "replaced"},
            {
                "path": "USRDIR/openmw/wp1138-cloud-manual-composite.enabled",
                "change": "added",
            },
        ],
        "ordinary_single_player_route_repeated": route_ok,
        "candidate_marker_is_exclusive_and_exact": (
            control["tty"].count(V2_MARKER) == 0
            and candidate["tty"].count(V2_MARKER) == 1
        ),
        "world_draw_accounting_preserved": (
            control["result"]["native_world_present_world_draws"]
            == candidate["result"]["native_world_present_world_draws"]
            == 469
            and abs(
                control["result"]["native_world_present_geometry_uploads"]
                - candidate["result"]["native_world_present_geometry_uploads"]
            )
            <= 1
        ),
        "frames_are_complete_and_pinned": (
            control["frame"]["width"] == candidate["frame"]["width"] == 1280
            and control["frame"]["height"] == candidate["frame"]["height"] == 720
            and control["frame"]["sha256"]
            == "31e1b7568e78f4adaf10337998de06771e10c6ebb8b2b472eb181af867c96488"
            and candidate["frame"]["sha256"]
            == "0bc53e5793713bbdb51b532f0d821ca91b91568822987e5efcdc5b169461ff64"
        ),
        "control_reproduces_ordinary_tint": (
            control["frame"]["ordinary_tint_pixels"] == 18123
            and control["frame"]["manual_tint_pixels"] == 0
        ),
        "manual_path_removes_ordinary_tint": candidate["frame"][
            "ordinary_tint_pixels"
        ]
        == 0,
        "manual_path_remains_one_lsb_and_ineffective": (
            candidate["frame"]["manual_tint_pixels"] == 4249
            and candidate["frame"]["manual_tint_bounds"] == [449, 1, 754, 32]
            and candidate["frame"]["base_atmosphere_pixels"]
            > control["frame"]["base_atmosphere_pixels"] + 14000
        ),
        "no_fatal_allocation_or_cadence_regression": (
            all(
                run["result"]["fatal_lines"] == 0
                and run["result"]["cell_enomem_lines"] == 0
                and run["result"]["wp1055_std_bad_alloc_count"] == 0
                for run in runs
            )
            and min(run["result"]["wp1055_sim_fps_average"] for run in runs) >= 40.0
        ),
        "v1_wrong_background_is_explicitly_rejected": (
            sha256(REJECTED_V1_CONTROL / FRAME)
            == "e7c8401085f31ef3ecdd71cee89f86476affeaaccadec837c6cefc74d5383e3a"
            and sha256(REJECTED_V1 / FRAME)
            == "42af2c516eafdaeb0f0dd8355b30c60031c2c3a5502c081ff57d2af743605c24"
            and (REJECTED_V1 / "TTY.log").read_text(
                encoding="utf-8", errors="replace"
            ).count(V1_MARKER)
            == 1
        ),
        "release_and_claim_boundaries_preserved": (
            not control_stage["release_behavior_promoted"]
            and not candidate_stage["release_behavior_promoted"]
            and not candidate_stage["physical_ps3_evidence"]
            and not candidate_stage["single_player_start_to_visible_world_gate_complete"]
            and not candidate_stage["tes3mp_start_to_visible_world_gate_complete"]
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1138",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "candidate_accepted": False,
        "release_behavior_promoted": False,
        "physical_ps3_evidence": False,
        "classification": (
            "manual X8 cloud composition over the current atmosphere removes the "
            "ordinary two-LSB tint but still yields only a one-LSB output"
        ),
        "runs": [
            {
                "evidence": run["evidence"],
                "world_draws": run["result"]["native_world_present_world_draws"],
                "geometry_uploads": run["result"]["native_world_present_geometry_uploads"],
                "simulation_fps_average": run["result"]["wp1055_sim_fps_average"],
                "frame": run["frame"],
            }
            for run in runs
        ],
        "rejected_v1": {
            "reason": "fog-color background replaced the entire sky with the pale horizon clear",
            "control_evidence": str(REJECTED_V1_CONTROL.relative_to(ROOT)),
            "candidate_evidence": str(REJECTED_V1.relative_to(ROOT)),
        },
        "causal_result": {
            "missing_environment_geometry_owner": False,
            "world_geometry_and_depth_preserved": True,
            "visible_cloud_texture_restored": False,
            "manual_destination_background_corrected": True,
            "current_cloud_source_result_material_enough_for_promotion": False,
            "next_boundary": (
                "leave cloud behavior unpromoted and reconstruct pass-0 atmosphere "
                "alpha against the normal fog-colored clear in a release-disabled probe"
            ),
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "cloud texture remains effectively invisible",
            "desktop-matched atmosphere fade remains absent",
            "broad world completeness remains open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1138_CLOUD_MANUAL_COMPOSITE passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"candidate_accepted={int(report['candidate_accepted'])} "
        f"tints={control['frame']['ordinary_tint_pixels']}->{candidate['frame']['manual_tint_pixels']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
