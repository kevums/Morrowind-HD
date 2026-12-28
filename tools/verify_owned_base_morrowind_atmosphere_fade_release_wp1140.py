#!/usr/bin/env python3
"""Verify and reject the WP1140 exact material-alpha atmosphere candidate."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from verify_owned_base_morrowind_atmosphere_manual_fade_wp1139 import frame_metrics


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "reports/runtime/wp1140-atmosphere-fade-release-rpcs3-0001"
STAGE = ROOT / "artifacts/diagnostics/wp1140-owned-base-morrowind-atmosphere-fade-release-rpcs3-v1"
WP1139_REPORT = ROOT / "reports/renderer/wp1139-atmosphere-manual-fade.json"
REPORT = ROOT / "reports/renderer/wp1140-atmosphere-exact-alpha-rejection.json"
FRAME = "openmw_ps3_wp961_door_transition_frame.ppm"
EBOOT_SHA256 = "e07c3fefea4d41afbc8084f1bd8fddce931158fa2efba657dd99790b4540bbeb"
MARKER = (
    "OPENMW_PS3_WP1140_ATMOSPHERE_FADE_RELEASE schema=1 release_default=1 "
    "sky_pass=0 surface=x8r8g8b8 hardware_blend=disabled "
    "background=fog_clear alpha=material_emission_times_pass_color "
    "desktop_contract=wp1124 world_depth_occlusion=preserved"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8-sig"))
    tty = (EVIDENCE / "TTY.log").read_text(encoding="utf-8", errors="replace")
    stage = json.loads((STAGE / "result.json").read_text(encoding="utf-8"))
    wp1139 = json.loads(WP1139_REPORT.read_text(encoding="utf-8"))
    frame = frame_metrics(EVIDENCE / FRAME)
    samples = frame["vertical_samples_y_0_to_320_step_32"]
    checks = {
        "exact_executable_and_stage_pinned": (
            result["eboot_sha256"] == stage["eboot_sha256"] == EBOOT_SHA256
            and sha256(STAGE / "PAYLOAD-SHA256SUMS")
            == "bc0ef1a83072ea032552ae68604ca22e69621af797f15fc752a226ec89b4e777"
            and stage["only_payload_changes_from_wp1135"]
            == [{"path": "USRDIR/EBOOT.BIN", "change": "replaced"}]
        ),
        "no_enable_sentinel_and_candidate_rejected": (
            stage["wp1140_enable_sentinel_absent"]
            and stage["wp1140_exact_openmw_atmosphere_alpha"]
            and stage["wp1140_release_candidate_rejected"]
            and not stage["release_behavior_promoted"]
            and not (STAGE / "stage/USRDIR/openmw/wp1139-atmosphere-manual-fade.enabled").exists()
        ),
        "ordinary_single_player_route_completed": (
            result["wp1055_stage_matched"]
            and result["renderer_handoff_ready"]
            and result["required_content_loaded"]
            and result["new_game_start_observed"]
            and result["cell_activation_observed"]
            and result["native_world_active_observed"]
            and result["wp1055_complete_count"] == 1
            and result["wp1055_failure_count"] == 0
        ),
        "release_candidate_marker_exact": tty.count(MARKER) == 1,
        "world_geometry_and_depth_preserved": (
            result["native_world_present_world_draws"] == 469
            and result["native_world_present_geometry_uploads"] == 211
        ),
        "frame_complete_and_pinned": (
            frame["width"] == 1280
            and frame["height"] == 720
            and frame["sha256"]
            == "84adeab5bd8d933a8919dd927c98e1a1f7cf3d395d449c91de5ee607ef645828"
        ),
        "effective_atmosphere_alpha_is_zero": (
            frame["clean_sky_unique_colors"] == 2
            and frame["clean_sky_dominant_fraction"] > 0.997
            and all(sample == [245, 235, 224] for sample in samples)
        ),
        "zero_seam_is_not_sufficient_for_acceptance": (
            frame["seam_absolute_delta"] == [0, 0, 0]
            and frame["seam_before"] == frame["seam_after"] == [245, 235, 224]
        ),
        "wp1139_control_proves_vertex_alpha_path": (
            wp1139["passed"]
            and wp1139["candidate_accepted"]
            and wp1139["runs"][1]["frame"]["clean_sky_unique_colors"] == 209
            and wp1139["runs"][1]["frame"]["seam_absolute_delta"] == [0, 0, 0]
        ),
        "no_fatal_allocation_or_material_cadence_failure": (
            result["fatal_lines"] == 0
            and result["cell_enomem_lines"] == 0
            and result["wp1055_std_bad_alloc_count"] == 0
            and result["wp1055_sim_fps_average"] >= 40.0
        ),
        "claim_boundaries_preserved": (
            not stage["physical_ps3_evidence"]
            and not stage["single_player_start_to_visible_world_gate_complete"]
            and not stage["tes3mp_start_to_visible_world_gate_complete"]
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1140",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "candidate_accepted": False,
        "release_behavior_promoted": False,
        "physical_ps3_evidence": False,
        "classification": (
            "the current PS3 atmosphere material emission alpha is effectively zero, "
            "so the exact-alpha candidate collapses the sky to fog clear"
        ),
        "evidence": str(EVIDENCE.relative_to(ROOT)),
        "world_draws": result["native_world_present_world_draws"],
        "geometry_uploads": result["native_world_present_geometry_uploads"],
        "simulation_fps_average": result["wp1055_sim_fps_average"],
        "frame": frame,
        "causal_result": {
            "missing_environment_geometry_owner": False,
            "world_geometry_and_depth_preserved": True,
            "material_emission_alpha_usable_for_atmosphere_fade": False,
            "vertex_pass_color_alpha_path_already_proven": True,
            "next_boundary": (
                "normalize atmosphere material alpha to one on PS3 and promote the "
                "already-proven pass-color fade without a sentinel"
            ),
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "release-default atmosphere fade remains open after WP1140 rejection",
            "visible cloud texture remains effectively invisible",
            "broad world completeness remains open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1140_ATMOSPHERE_EXACT_ALPHA_REJECTION passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"candidate_accepted={int(report['candidate_accepted'])} "
        f"colors={frame['clean_sky_unique_colors']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
