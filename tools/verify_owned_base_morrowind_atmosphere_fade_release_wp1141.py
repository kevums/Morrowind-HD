#!/usr/bin/env python3
"""Verify the WP1141 no-sentinel normalized-alpha atmosphere release."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from verify_owned_base_morrowind_atmosphere_manual_fade_wp1139 import frame_metrics


ROOT = Path(__file__).resolve().parents[1]
RUNS = (
    ROOT / "reports/runtime/wp1141-atmosphere-fade-release-rpcs3-0001",
    ROOT / "reports/runtime/wp1141-atmosphere-fade-release-rpcs3-0002",
)
STAGE = ROOT / "artifacts/diagnostics/wp1141-owned-base-morrowind-atmosphere-fade-release-rpcs3-v1"
WP1139_REPORT = ROOT / "reports/renderer/wp1139-atmosphere-manual-fade.json"
WP1140_REPORT = ROOT / "reports/renderer/wp1140-atmosphere-exact-alpha-rejection.json"
REPORT = ROOT / "reports/renderer/wp1141-atmosphere-fade-release.json"
FRAME = "openmw_ps3_wp961_door_transition_frame.ppm"
EBOOT_SHA256 = "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709"
MARKER = (
    "OPENMW_PS3_WP1141_ATMOSPHERE_FADE_RELEASE schema=1 release_default=1 "
    "sky_pass=0 surface=x8r8g8b8 hardware_blend=disabled "
    "background=fog_clear alpha=pass_color emission_alpha=normalized_one "
    "desktop_contract=wp1124 world_depth_occlusion=preserved"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_run(directory: Path) -> dict[str, object]:
    return {
        "evidence": str(directory.relative_to(ROOT)),
        "result": json.loads((directory / "result.json").read_text(encoding="utf-8-sig")),
        "tty": (directory / "TTY.log").read_text(encoding="utf-8", errors="replace"),
        "frame": frame_metrics(directory / FRAME),
    }


def main() -> int:
    runs = tuple(load_run(directory) for directory in RUNS)
    stage = json.loads((STAGE / "result.json").read_text(encoding="utf-8"))
    wp1139 = json.loads(WP1139_REPORT.read_text(encoding="utf-8"))
    wp1140 = json.loads(WP1140_REPORT.read_text(encoding="utf-8"))
    expected_hashes = (
        "9d6482b25cefaa52a531f8d0eb75f5e784c9541c1feece63a31a372aba5a88d1",
        "1f1dbea717f02cc768c9c4b27b2f6bc4421927fdb4b31ef7541f731326560726",
    )
    checks = {
        "release_stage_and_executable_pinned": (
            stage["eboot_sha256"] == EBOOT_SHA256
            and sha256(STAGE / "PAYLOAD-SHA256SUMS")
            == "fbdfc38bc0f57993f42909a5843a8b8f520ca667810f356d44385009aec12012"
            and stage["only_payload_changes_from_wp1135"]
            == [{"path": "USRDIR/EBOOT.BIN", "change": "replaced"}]
            and all(run["result"]["eboot_sha256"] == EBOOT_SHA256 for run in runs)
        ),
        "no_sentinel_release_contract": (
            stage["wp1141_atmosphere_fade_release_default"]
            and stage["wp1141_atmosphere_emission_alpha_normalized"]
            and stage["wp1141_vertex_pass_color_alpha_preserved"]
            and stage["wp1141_enable_sentinel_absent"]
            and stage["release_behavior_promoted"]
            and not (STAGE / "stage/USRDIR/openmw/wp1139-atmosphere-manual-fade.enabled").exists()
        ),
        "ordinary_single_player_route_repeated": all(
            run["result"]["wp1055_stage_matched"]
            and run["result"]["renderer_handoff_ready"]
            and run["result"]["required_content_loaded"]
            and run["result"]["new_game_start_observed"]
            and run["result"]["cell_activation_observed"]
            and run["result"]["native_world_active_observed"]
            and run["result"]["wp1055_complete_count"] == 1
            and run["result"]["wp1055_failure_count"] == 0
            for run in runs
        ),
        "release_marker_exact_each_run": all(run["tty"].count(MARKER) == 1 for run in runs),
        "world_geometry_and_depth_preserved": (
            all(run["result"]["native_world_present_world_draws"] == 469 for run in runs)
            and {run["result"]["native_world_present_geometry_uploads"] for run in runs}
            <= {210, 211}
        ),
        "frames_complete_and_pinned": all(
            run["frame"]["width"] == 1280
            and run["frame"]["height"] == 720
            and run["frame"]["sha256"] == expected
            for run, expected in zip(runs, expected_hashes, strict=True)
        ),
        "material_gradient_repeats": (
            [run["frame"]["clean_sky_unique_colors"] for run in runs] == [209, 210]
            and all(run["frame"]["clean_sky_dominant_fraction"] < 0.011 for run in runs)
            and all(
                all(
                    samples[index][0] < samples[index + 1][0]
                    and samples[index][1] < samples[index + 1][1]
                    for index in range(len(samples) - 1)
                )
                for samples in (
                    run["frame"]["vertical_samples_y_0_to_320_step_32"]
                    for run in runs
                )
            )
        ),
        "hard_seam_removed_each_run": all(
            run["frame"]["seam_absolute_delta"] == [0, 0, 0]
            and run["frame"]["seam_after"] == [245, 235, 224]
            for run in runs
        ),
        "accepted_and_rejected_precursors_resolved": (
            wp1139["candidate_accepted"]
            and not wp1139["release_behavior_promoted"]
            and not wp1140["candidate_accepted"]
            and not wp1140["release_behavior_promoted"]
        ),
        "warmed_cadence_and_safety_pass": (
            runs[1]["result"]["wp1055_sim_fps_average"] >= 41.0
            and all(
                run["result"]["fatal_lines"] == 0
                and run["result"]["cell_enomem_lines"] == 0
                and run["result"]["wp1055_std_bad_alloc_count"] == 0
                for run in runs
            )
        ),
        "claim_boundaries_preserved": (
            not stage["physical_ps3_evidence"]
            and not stage["single_player_start_to_visible_world_gate_complete"]
            and not stage["tes3mp_start_to_visible_world_gate_complete"]
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1141",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "release_behavior_promoted": True,
        "physical_ps3_evidence": False,
        "classification": (
            "the no-sentinel PS3 pass-0 path now normalizes atmosphere material "
            "alpha and reproduces the desktop-required vertex-alpha fog gradient"
        ),
        "runs": [
            {
                "evidence": run["evidence"],
                "llvm_compilation_observed": run["result"]["llvm_compilation_observed"],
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
            "flat_atmosphere_owner": "ineffective X8 alpha blend plus zero PS3 material emission alpha",
            "release_default_atmosphere_fade_restored": True,
            "world_geometry_and_depth_preserved": True,
            "visible_cloud_texture_restored": False,
            "next_boundary": (
                "return to the base single-player world audit and select a new spatial "
                "coverage or interaction gate instead of repeating the rejected cloud blend"
            ),
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "visible cloud texture remains effectively invisible",
            "additional single-player viewing directions, cells, and interactions remain uncertified",
            "broad world completeness remains open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1141_ATMOSPHERE_FADE_RELEASE passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"colors={runs[0]['frame']['clean_sky_unique_colors']}/"
        f"{runs[1]['frame']['clean_sky_unique_colors']} "
        f"fps_warm={runs[1]['result']['wp1055_sim_fps_average']:.3f}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
