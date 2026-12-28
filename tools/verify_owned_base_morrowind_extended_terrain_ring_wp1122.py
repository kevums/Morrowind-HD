#!/usr/bin/env python3
"""Verify the WP1122 3x3/5x5 LAND-ring exterior diagnostic."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

try:
    from verify_owned_base_morrowind_wide_exterior_view_wp1121 import (
        healthy,
        image_metrics,
        load_run,
        marker_summary,
    )
except ModuleNotFoundError:
    from tools.verify_owned_base_morrowind_wide_exterior_view_wp1121 import (
        healthy,
        image_metrics,
        load_run,
        marker_summary,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001"
DEFAULT_PROBE = ROOT / "reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0003"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-marsh-view-rpcs3-v1"
DEFAULT_PROBE_STAGE = ROOT / "artifacts/diagnostics/wp1122-owned-base-morrowind-extended-terrain-ring-rpcs3-v1"
CONTROL_EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
PROBE_EBOOT_SHA256 = "9a97a712690668434a358fb9ad5cca7d9032f7a8e6967e914fc93aeea0666064"
PROBE_RAW_SHA256 = "1c7b54cdd41d32e11f623ce58dbc8bebf1214ae60639283bddf66bf419d345ac"
EXPECTED_OPD_SIZE = "0x280578"
EXTENDED_RING_MARKER = re.compile(
    r"^OPENMW_PS3_WP1122_EXTENDED_TERRAIN_RING schema=1 diagnostic=1 "
    r"radius=2 active_cells=25 player_cell_initial_min=8 player_cell_initial_max=20 "
    r"neighbor_initial_refs=0 dynamic_activation_radius=2048 dynamic_activation_budget=8 "
    r"land_only=1 same_ground_cover_policy=1 release_default=0$",
    re.MULTILINE,
)
BOUNDED_RING_MARKER = re.compile(
    r"^OPENMW_PS3_WP1112_BOUNDED_TERRAIN_RING .*$",
    re.MULTILINE,
)
EXTENDED_GRID_MARKER = re.compile(
    r"^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=2 player_x=-2 player_y=-9 "
    r"departing_interior=1 cache_trimmed=1 .*$",
    re.MULTILINE,
)
RESIDENCY_MARKER = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 cell_x=(?P<x>-?[0-9]+) "
    r"cell_y=(?P<y>-?[0-9]+) activation_radius=2048\.0 retirement_radius=2560\.0 "
    r"residents=(?P<residents>[0-9]+) dormant=(?P<dormant>[0-9]+) dynamic=1 "
    r"player_x=-8481\.977 player_y=-73626\.828$",
    re.MULTILINE,
)


def summarize(
    run: dict[str, object], markers: dict[str, object], metrics: dict[str, object]
) -> dict[str, object]:
    result = run["result"]
    return {
        "evidence": str(run["path"].relative_to(ROOT)).replace("\\", "/"),
        "result_sha256": run["result_sha256"],
        "tty_sha256": run["tty_sha256"],
        "panorama_sha256": run["panorama_sha256"],
        "width": run["width"],
        "height": run["height"],
        "markers": markers,
        "image_metrics": metrics,
        "maximum_exterior_residents": result.get("wp1120_maximum_exterior_residents"),
        "minimum_available_bytes": result.get("wp1120_minimum_available_bytes"),
        "ground_cover_activation_count": result.get("wp1120_ground_cover_activation_count"),
        "forbidden_distant_activation_count": result.get("wp1120_forbidden_distant_activation_count"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        "local_view_gate_passed": result.get("wp1121_wide_exterior_view_gate_passed"),
        "local_extended_ring_gate_passed": result.get("wp1122_extended_terrain_ring_gate_passed"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--probe", type=Path, default=DEFAULT_PROBE)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--probe-stage", type=Path, default=DEFAULT_PROBE_STAGE)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "reports/renderer/wp1122-extended-terrain-ring.json"
    )
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    probe = load_run(args.probe.resolve(strict=True))
    control_stage = json.loads(
        (args.control_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8")
    )
    probe_stage = json.loads(
        (args.probe_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8")
    )
    control_result = control["result"]
    probe_result = probe["result"]
    control_markers = marker_summary(control)
    probe_markers = marker_summary(probe)
    control_metrics = image_metrics(control)
    probe_metrics = image_metrics(probe)
    extended_markers = list(EXTENDED_RING_MARKER.finditer(probe["tty"]))
    bounded_markers = list(BOUNDED_RING_MARKER.finditer(probe["tty"]))
    grid_markers = list(EXTENDED_GRID_MARKER.finditer(probe["tty"]))
    residency = list(RESIDENCY_MARKER.finditer(probe["tty"]))
    center = [
        match
        for match in residency
        if match.group("x") == "-2"
        and match.group("y") == "-9"
        and match.group("residents") == "20"
    ]
    neighbors = [
        match
        for match in residency
        if not (match.group("x") == "-2" and match.group("y") == "-9")
        and match.group("residents") == "0"
    ]
    control_memory = int(control_result.get("wp1120_minimum_available_bytes", 0))
    probe_memory = int(probe_result.get("wp1120_minimum_available_bytes", 0))
    control_fps = float(control_result.get("wp1055_sim_fps_average", 0.0))
    probe_fps = float(probe_result.get("wp1055_sim_fps_average", 0.0))
    pale_delta = int(probe_metrics["pale_horizon_pixels"]) - int(
        control_metrics["pale_horizon_pixels"]
    )
    dark_delta = int(probe_metrics["dark_world_pixels"]) - int(
        control_metrics["dark_world_pixels"]
    )

    checks = {
        "compile_time_ab_stage_contract": (
            control_stage.get("work_package") == "WP-1121"
            and control_stage.get("wide_exterior_view_mode") == "marsh-view"
            and control_stage.get("wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
            and probe_stage.get("work_package") == "WP-1122"
            and probe_stage.get("terrain_ring_mode") == "extended-5x5"
            and probe_stage.get("exterior_active_grid_radius") == 2
            and probe_stage.get("exterior_active_cell_capacity") == 25
            and probe_stage.get("land_only_extension") is True
            and probe_stage.get("single_compile_time_constant_source_delta") is True
            and probe_stage.get("same_open_marsh_view") is True
            and probe_stage.get("same_ground_cover_residency_policy") is True
            and probe_stage.get("same_eboot_pair") is False
        ),
        "known_good_probe_binary_shape": (
            probe_stage.get("wp1122_eboot_sha256") == PROBE_EBOOT_SHA256
            and probe_stage.get("wp1122_raw_openmw_sha256") == PROBE_RAW_SHA256
            and probe_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and probe_stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "only_staged_payload_change_is_eboot": (
            probe_stage.get("only_payload_changes_from_wp1121_marsh_source")
            == ["USRDIR/EBOOT.BIN"]
            and probe_stage.get("control_wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
        ),
        "extended_ring_marker_exact": (
            len(extended_markers) == 1 and len(bounded_markers) == 0
        ),
        "extended_grid_policy_exact": len(grid_markers) == 1,
        "twenty_five_land_cells_registered": (
            len(residency) == 25 and len(center) == 1 and len(neighbors) == 24
        ),
        "local_runtime_gates": (
            probe_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and probe_result.get("wp1120_distant_ground_cover_gate_passed") is True
            and probe_result.get("wp1121_wide_exterior_view_gate_passed") is True
            and probe_result.get("wp1122_extended_terrain_ring_gate_passed") is True
            and probe_result.get("wp1122_rpcs3_no_enomem_observed") is True
            and probe_result.get("wp1122_extended_terrain_ring_safe") is False
        ),
        "healthy_rpc3_pair": healthy(control) and healthy(probe),
        "same_exact_marsh_target": (
            control_markers["mode"] == "marsh"
            and probe_markers["mode"] == "marsh"
            and control_markers["target_x"] == probe_markers["target_x"] == -10050.0
            and control_markers["target_y"] == probe_markers["target_y"] == -75850.0
        ),
        "same_ground_cover_policy_observed": (
            control_result.get("wp1120_ground_cover_activation_count") == 34
            and probe_result.get("wp1120_ground_cover_activation_count") == 34
            and control_result.get("wp1120_forbidden_distant_activation_count") == 0
            and probe_result.get("wp1120_forbidden_distant_activation_count") == 0
        ),
        "panorama_pair_valid": (
            (control["width"], control["height"]) == (1280, 720)
            and (probe["width"], probe["height"]) == (1280, 720)
            and control["panorama_sha256"] != probe["panorama_sha256"]
        ),
        "near_world_remains_visible": (
            control_metrics["dark_world_pixels"] >= 350_000
            and probe_metrics["dark_world_pixels"] >= 350_000
            and control_metrics["bottom_quarter_dark_world_pixels"] >= 200_000
            and probe_metrics["bottom_quarter_dark_world_pixels"] >= 200_000
        ),
        "pale_horizon_unchanged": (
            control_metrics["pale_horizon_first_row"]
            == probe_metrics["pale_horizon_first_row"]
            == 312
            and control_metrics["pale_horizon_last_row"]
            == probe_metrics["pale_horizon_last_row"]
            == 425
            and control_metrics["pale_horizon_row_span"]
            == probe_metrics["pale_horizon_row_span"]
            == 114
            and abs(pale_delta) <= 1_000
            and abs(dark_delta) <= 2_500
        ),
        "no_guest_memory_failure_and_performance_bounded": (
            probe_result.get("fatal_lines") == 0
            and probe_result.get("cell_enomem_lines") == 0
            and probe_result.get("wp1055_std_bad_alloc_count") == 0
            and probe_memory >= 8_000_000
            and probe_fps >= 30.0
        ),
        "extended_ring_memory_cost_observed": (
            control_memory - probe_memory >= 4 * 1024 * 1024
            and probe_memory < 8 * 1024 * 1024
        ),
        "claims_remain_open": (
            probe_stage.get("release_behavior_promoted") is False
            and probe_stage.get("production_behavior_changed") is False
            and probe_stage.get("extended_terrain_ring_safe") is False
            and probe_stage.get("broad_world_complete") is False
            and probe_stage.get("single_player_start_to_visible_world_gate_complete") is False
            and probe_stage.get("tes3mp_start_to_visible_world_gate_complete") is False
            and probe_stage.get("physical_ps3_evidence") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1122",
        "passed": all(checks.values()),
        "classification": "five_by_five_land_ring_does_not_close_pale_horizon_and_costs_memory",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "control_eboot_sha256": CONTROL_EBOOT_SHA256,
        "probe_eboot_sha256": PROBE_EBOOT_SHA256,
        "probe_raw_openmw_sha256": PROBE_RAW_SHA256,
        "ps3_opd_size_hex": EXPECTED_OPD_SIZE,
        "unsafe_extra_function_descriptors": 0,
        "control": summarize(control, control_markers, control_metrics),
        "probe": summarize(probe, probe_markers, probe_metrics),
        "pale_horizon_pixel_delta": pale_delta,
        "dark_world_pixel_delta": dark_delta,
        "minimum_available_byte_delta": probe_memory - control_memory,
        "simulation_fps_delta": probe_fps - control_fps,
        "terrain_ring_radius_is_pale_horizon_owner": False,
        "extended_terrain_ring_promoted": False,
        "pale_horizon_discontinuity_present": True,
        "pale_horizon_root_cause_proven": False,
        "near_terrain_visible_in_rpcs3": True,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "cold_compile_evidence": "reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0001",
        "partial_warm_timeout_evidence": "reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0002",
        "accepted_evidence": "reports/runtime/wp1122-base-morrowind-extended-terrain-ring-v1-rpcs3-0003",
        "accepted_evidence_terminated_after_durable_marker": True,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "classify_the_pale_band_as_background_clear_fog_or_atmosphere_output_without_expanding_reference_residency",
    }
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1122_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"pale={control_metrics['pale_horizon_pixels']}/{probe_metrics['pale_horizon_pixels']} "
        f"memory={control_memory}/{probe_memory}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
