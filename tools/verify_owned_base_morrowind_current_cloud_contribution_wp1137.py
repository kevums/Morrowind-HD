#!/usr/bin/env python3
"""Verify current same-EBOOT cloud control/suppression/control evidence."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL_A = ROOT / "reports/runtime/wp1137-current-cloud-control-rpcs3-0001"
SUPPRESSED = ROOT / "reports/runtime/wp1137-current-cloud-suppressed-rpcs3-0001"
CONTROL_B = ROOT / "reports/runtime/wp1137-current-cloud-control-rpcs3-0002"
STAGE = ROOT / "artifacts/diagnostics/wp1137-owned-base-morrowind-cloud-suppressed-rpcs3-v1"
REPORT = ROOT / "reports/renderer/wp1137-current-cloud-framebuffer-contribution.json"
FRAME = "openmw_ps3_wp961_door_transition_frame.ppm"
EBOOT_SHA256 = "2d9906a981507ff867e7de83aa6d6ad02181286cf75f25aa49223cea941bfa6d"
BASE = (117, 160, 215)
TINTS = ((117, 158, 213), (117, 160, 213), (117, 159, 213))
SUPPRESSION_MARKER = (
    "OPENMW_PS3_WP1002_SKY_PASS_FILTER schema=1 suppress_clouds=1"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ppm(path: Path) -> tuple[int, int, bytes]:
    magic, dimensions, maximum, pixels = path.read_bytes().split(b"\n", 3)
    width, height = (int(value) for value in dimensions.split())
    if magic != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    return width, height, pixels


def frame_metrics(path: Path) -> dict[str, object]:
    width, height, pixels = load_ppm(path)
    colors = Counter(
        tuple(pixels[offset : offset + 3]) for offset in range(0, len(pixels), 3)
    )
    tint_counts = {str(color): colors[color] for color in TINTS}
    tint_points: list[tuple[int, int]] = []
    for offset in range(0, len(pixels), 3):
        if tuple(pixels[offset : offset + 3]) in TINTS:
            index = offset // 3
            tint_points.append((index % width, index // width))
    bounds = None
    if tint_points:
        bounds = [
            min(point[0] for point in tint_points),
            min(point[1] for point in tint_points),
            max(point[0] for point in tint_points),
            max(point[1] for point in tint_points),
        ]
    return {
        "sha256": sha256(path),
        "width": width,
        "height": height,
        "first_pixel": list(pixels[0:3]),
        "base_atmosphere_pixels": colors[BASE],
        "cloud_tint_counts": tint_counts,
        "cloud_tint_pixels": sum(tint_counts.values()),
        "cloud_tint_bounds": bounds,
    }


def load_run(directory: Path) -> dict[str, object]:
    result = json.loads((directory / "result.json").read_text(encoding="utf-8-sig"))
    tty = (directory / "TTY.log").read_text(encoding="utf-8", errors="replace")
    return {
        "directory": str(directory.relative_to(ROOT)),
        "result": result,
        "tty": tty,
        "frame": frame_metrics(directory / FRAME),
    }


def main() -> int:
    control_a = load_run(CONTROL_A)
    suppressed = load_run(SUPPRESSED)
    control_b = load_run(CONTROL_B)
    stage = json.loads((STAGE / "result.json").read_text(encoding="utf-8"))
    runs = (control_a, suppressed, control_b)
    control_tints = (
        control_a["frame"]["cloud_tint_pixels"],
        control_b["frame"]["cloud_tint_pixels"],
    )
    assert all(isinstance(value, int) for value in control_tints)
    tint_spread = abs(control_tints[0] - control_tints[1])
    route_ok = all(
        run["result"]["wp1055_stage_matched"]
        and run["result"]["renderer_handoff_ready"]
        and run["result"]["required_content_loaded"]
        and run["result"]["new_game_start_observed"]
        and run["result"]["cell_activation_observed"]
        and run["result"]["native_world_active_observed"]
        and run["result"]["wp1055_complete_count"] == 1
        and run["result"]["wp1055_failure_count"] == 0
        and "OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=" in run["tty"]
        and " captured=1" in run["tty"]
        for run in runs
    )
    checks = {
        "same_current_executable": all(
            run["result"]["eboot_sha256"] == EBOOT_SHA256 for run in runs
        ),
        "stage_adds_only_cloud_suppression_sentinel": stage[
            "only_payload_changes_from_wp1135"
        ]
        == [
            {
                "path": "USRDIR/openmw/wp1002-suppress-clouds.enabled",
                "change": "added",
            }
        ],
        "stage_manifest_pinned": sha256(STAGE / "PAYLOAD-SHA256SUMS")
        == "c8308fc3eda02a4ab57bb3b068fe140ebbbff2b0a45e68a1852ab47509346d41",
        "ordinary_single_player_route_repeated": route_ok,
        "suppression_marker_is_exclusive": control_a["tty"].count(SUPPRESSION_MARKER)
        == 0
        and suppressed["tty"].count(SUPPRESSION_MARKER) == 1
        and control_b["tty"].count(SUPPRESSION_MARKER) == 0,
        "world_draw_accounting_preserved": control_a["result"][
            "native_world_present_world_draws"
        ]
        == control_b["result"]["native_world_present_world_draws"]
        == 469
        and suppressed["result"]["native_world_present_world_draws"] == 469,
        "frames_are_complete_720p": all(
            run["frame"]["width"] == 1280 and run["frame"]["height"] == 720
            for run in runs
        ),
        "frame_hashes_pinned": control_a["frame"]["sha256"]
        == "923624accc34a96234bb22a940b606203105605e9fc5192c1d1bbfe704c0eb68"
        and suppressed["frame"]["sha256"]
        == "6efe2e98aab8e67f9b4154c25cc0a1646aa8faf7d2fa071a6c69b323a241afcf"
        and control_b["frame"]["sha256"]
        == "1b159dc49f5060a532a5182064a666ac3b09fdc3d5ed221585a61ef53c186c41",
        "control_tint_reproduces": control_tints[0] > 18000
        and control_tints[1] > 18000
        and tint_spread <= 32,
        "suppression_removes_exact_tint": suppressed["frame"]["cloud_tint_pixels"]
        == 0,
        "tint_is_confined_to_top_cloud_strip": control_a["frame"][
            "cloud_tint_bounds"
        ]
        == [0, 0, 1180, 51]
        and control_b["frame"]["cloud_tint_bounds"] == [0, 0, 1184, 51],
        "flat_atmosphere_expands_when_clouds_suppressed": suppressed["frame"][
            "base_atmosphere_pixels"
        ]
        > control_a["frame"]["base_atmosphere_pixels"] + 18000
        and suppressed["frame"]["base_atmosphere_pixels"]
        > control_b["frame"]["base_atmosphere_pixels"] + 18000,
        "cloud_output_is_only_two_lsb_levels": control_a["frame"]["first_pixel"]
        == control_b["frame"]["first_pixel"]
        == [117, 160, 213]
        and suppressed["frame"]["first_pixel"] == [117, 160, 215],
        "no_fatal_or_allocation_failure": all(
            run["result"]["fatal_lines"] == 0
            and run["result"]["cell_enomem_lines"] == 0
            and run["result"]["wp1055_std_bad_alloc_count"] == 0
            for run in runs
        ),
        "cadence_remains_usable": min(
            run["result"]["wp1055_sim_fps_average"] for run in runs
        )
        >= 40.0,
        "claim_boundary_preserved": not stage["physical_ps3_evidence"]
        and not stage["single_player_start_to_visible_world_gate_complete"]
        and not stage["tes3mp_start_to_visible_world_gate_complete"],
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1137",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "same_executable_control_suppressed_control": True,
        "physical_ps3_evidence": False,
        "runs": [
            {
                "evidence": run["directory"],
                "world_draws": run["result"]["native_world_present_world_draws"],
                "geometry_uploads": run["result"][
                    "native_world_present_geometry_uploads"
                ],
                "simulation_fps_average": run["result"]["wp1055_sim_fps_average"],
                "frame": run["frame"],
            }
            for run in runs
        ],
        "classification": (
            "current cloud pass 2 is present but produces only a reproducible "
            "one-to-two-LSB tint in the top 52 rows"
        ),
        "causal_result": {
            "cloud_draw_present_in_controls": True,
            "cloud_draw_removed_in_suppressed_variant": True,
            "flat_atmosphere_owner": "pass 0 atmosphere plus fog-colored clear",
            "missing_environment_geometry_owner": False,
            "visible_cloud_texture_restored": False,
            "next_boundary": (
                "replace the ineffective X8 source-alpha cloud composite with a "
                "release-disabled manual fog-background composite and validate it "
                "on the same current marsh frame"
            ),
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "cloud texture remains effectively invisible",
            "fog gradient and full sky fidelity remain open",
            "flat-blue openings behind scenery remain separately open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1137_CURRENT_CLOUD_CONTRIBUTION passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"tints={control_tints[0]}/0/{control_tints[1]} "
        f"fps_min={min(run['result']['wp1055_sim_fps_average'] for run in runs):.3f}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
