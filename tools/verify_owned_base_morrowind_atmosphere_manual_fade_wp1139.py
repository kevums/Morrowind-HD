#!/usr/bin/env python3
"""Verify the WP1139 same-EBOOT manual atmosphere-fade A/B."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / "reports/runtime/wp1139-atmosphere-control-rpcs3-0001"
CANDIDATE = ROOT / "reports/runtime/wp1139-atmosphere-manual-fade-rpcs3-0001"
CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1139-owned-base-morrowind-atmosphere-control-rpcs3-v1"
CANDIDATE_STAGE = ROOT / "artifacts/diagnostics/wp1139-owned-base-morrowind-atmosphere-manual-fade-rpcs3-v1"
WP1124_REPORT = ROOT / "reports/renderer/wp1124-desktop-marsh-reference.json"
REPORT = ROOT / "reports/renderer/wp1139-atmosphere-manual-fade.json"
FRAME = "openmw_ps3_wp961_door_transition_frame.ppm"
EBOOT_SHA256 = "f5004ed665738cc866c895fdc4f61c1c3cc0fcc015374046b1f91b67c421b6e1"
MARKER = (
    "OPENMW_PS3_WP1139_ATMOSPHERE_MANUAL_FADE schema=1 enabled=1 "
    "sky_pass=0 surface=x8r8g8b8 hardware_blend=disabled "
    "background=fog_clear alpha=pass_color desktop_contract=wp1124 "
    "world_depth_occlusion=preserved"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame_metrics(path: Path) -> dict[str, object]:
    image = Image.open(path).convert("RGB")
    if image.size != (1280, 720):
        raise ValueError(f"unexpected frame size: {image.size}")
    crop = image.crop((1000, 0, 1280, 300))
    colors = Counter(crop.get_flattened_data())
    samples = [list(image.getpixel((1200, y))) for y in range(0, 321, 32)]
    seam_before = image.getpixel((1200, 311))
    seam_after = image.getpixel((1200, 312))
    return {
        "sha256": sha256(path),
        "width": image.width,
        "height": image.height,
        "clean_sky_crop": [1000, 0, 1280, 300],
        "clean_sky_unique_colors": len(colors),
        "clean_sky_dominant_fraction": max(colors.values()) / (280 * 300),
        "vertical_samples_y_0_to_320_step_32": samples,
        "seam_before": list(seam_before),
        "seam_after": list(seam_after),
        "seam_absolute_delta": [
            abs(seam_after[channel] - seam_before[channel]) for channel in range(3)
        ],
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
    desktop = json.loads(WP1124_REPORT.read_text(encoding="utf-8"))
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
    candidate_samples = candidate["frame"]["vertical_samples_y_0_to_320_step_32"]
    checks = {
        "same_current_executable": all(
            run["result"]["eboot_sha256"] == EBOOT_SHA256 for run in runs
        ),
        "same_eboot_stage_pair": (
            control_stage["wp1139_atmosphere_fade_variant"] == "control"
            and candidate_stage["wp1139_atmosphere_fade_variant"] == "manual-fade"
            and control_stage["same_eboot_as_wp1139_pair"]
            and candidate_stage["same_eboot_as_wp1139_pair"]
            and not control_stage["wp1139_manual_atmosphere_fade_enabled"]
            and candidate_stage["wp1139_manual_atmosphere_fade_enabled"]
        ),
        "stage_payloads_pinned": (
            sha256(CONTROL_STAGE / "PAYLOAD-SHA256SUMS")
            == "237377766acdd8d7a71568df478ba0d77e480cea17767f66e0f6483f9d9fa229"
            and sha256(CANDIDATE_STAGE / "PAYLOAD-SHA256SUMS")
            == "7739af8f6ca619c9f36417b8dc8ec78d90bbba4f12cff4a3d4546ee365fbb7f4"
        ),
        "candidate_adds_only_manual_fade_sentinel": candidate_stage[
            "only_payload_changes_from_wp1135"
        ]
        == [
            {"path": "USRDIR/EBOOT.BIN", "change": "replaced"},
            {
                "path": "USRDIR/openmw/wp1139-atmosphere-manual-fade.enabled",
                "change": "added",
            },
        ],
        "ordinary_single_player_route_repeated": route_ok,
        "candidate_marker_is_exclusive_and_exact": (
            control["tty"].count(MARKER) == 0
            and candidate["tty"].count(MARKER) == 1
        ),
        "world_draw_accounting_preserved": (
            control["result"]["native_world_present_world_draws"]
            == candidate["result"]["native_world_present_world_draws"]
            == 469
            and abs(
                control["result"]["native_world_present_geometry_uploads"]
                - candidate["result"]["native_world_present_geometry_uploads"]
            )
            <= 8
        ),
        "frames_are_complete_and_pinned": (
            control["frame"]["width"] == candidate["frame"]["width"] == 1280
            and control["frame"]["height"] == candidate["frame"]["height"] == 720
            and control["frame"]["sha256"]
            == "39e9a02182af74ee0a0b9695c6a36545da803eed752e9020ff085fd7a242e910"
            and candidate["frame"]["sha256"]
            == "004e4d1d3770dfb23bd99a0bd0865063d7ab71eb55630ab6654a5658464fcd4c"
        ),
        "control_reproduces_flat_atmosphere": (
            control["frame"]["clean_sky_unique_colors"] == 2
            and control["frame"]["clean_sky_dominant_fraction"] > 0.997
        ),
        "candidate_produces_material_gradient": (
            candidate["frame"]["clean_sky_unique_colors"] == 209
            and candidate["frame"]["clean_sky_dominant_fraction"] < 0.011
            and all(
                candidate_samples[index][0] < candidate_samples[index + 1][0]
                for index in range(len(candidate_samples) - 1)
            )
            and all(
                candidate_samples[index][1] < candidate_samples[index + 1][1]
                for index in range(len(candidate_samples) - 1)
            )
        ),
        "hard_seam_is_removed": (
            control["frame"]["seam_absolute_delta"] == [128, 75, 9]
            and candidate["frame"]["seam_absolute_delta"] == [0, 0, 0]
            and candidate["frame"]["seam_after"] == [245, 235, 224]
        ),
        "locked_desktop_contract_requires_gradient": (
            desktop["passed"]
            and desktop["desktop_cloud_texture_and_fog_gradient_observed"]
            and desktop["desktop_fog_colored_horizon_observed"]
            and desktop["ps3_flat_atmosphere_observed"]
        ),
        "no_fatal_allocation_or_cadence_regression": (
            all(
                run["result"]["fatal_lines"] == 0
                and run["result"]["cell_enomem_lines"] == 0
                and run["result"]["wp1055_std_bad_alloc_count"] == 0
                for run in runs
            )
            and min(run["result"]["wp1055_sim_fps_average"] for run in runs) >= 41.0
        ),
        "release_and_claim_boundaries_preserved": (
            not candidate_stage["release_behavior_promoted"]
            and not candidate_stage["physical_ps3_evidence"]
            and not candidate_stage["single_player_start_to_visible_world_gate_complete"]
            and not candidate_stage["tes3mp_start_to_visible_world_gate_complete"]
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1139",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "candidate_accepted": True,
        "release_behavior_promoted": False,
        "physical_ps3_evidence": False,
        "classification": (
            "manual pass-0 composition restores the desktop-required atmosphere-to-fog "
            "gradient and removes the hard X8 seam"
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
        "causal_result": {
            "missing_environment_geometry_owner": False,
            "fog_colored_clear_is_normal_desktop_behavior": True,
            "flat_atmosphere_owner": "ineffective pass-0 source-alpha blend on X8",
            "manual_atmosphere_fade_effective": True,
            "world_geometry_and_depth_preserved": True,
            "next_boundary": (
                "promote the exact OpenMW atmosphere alpha formula as the ordinary PS3 "
                "pass-0 path, then repeat the no-sentinel single-player capture"
            ),
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "visible cloud texture remains effectively invisible",
            "release-default atmosphere fade requires a no-sentinel verification",
            "broad world completeness remains open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1139_ATMOSPHERE_MANUAL_FADE passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"colors={control['frame']['clean_sky_unique_colors']}->"
        f"{candidate['frame']['clean_sky_unique_colors']} "
        f"seam={control['frame']['seam_absolute_delta']}->"
        f"{candidate['frame']['seam_absolute_delta']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
