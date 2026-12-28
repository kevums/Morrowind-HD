#!/usr/bin/env python3
"""Verify the WP1123 clear-only color probe against the WP1121 marsh control."""

from __future__ import annotations

import argparse
from collections import Counter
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
DEFAULT_PROBE = ROOT / "reports/runtime/wp1123-base-morrowind-clear-background-probe-v1-rpcs3-0002"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-marsh-view-rpcs3-v1"
DEFAULT_PROBE_STAGE = ROOT / "artifacts/diagnostics/wp1123-owned-base-morrowind-clear-background-probe-rpcs3-v1"
CONTROL_EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
PROBE_EBOOT_SHA256 = "4aebe116a9d3f3ce12925ec3ecb46829d43ec2bb9acbcb15ced8d27529a5f185"
PROBE_RAW_SHA256 = "3b2b0c05e649745135d2a945498417624a699336bca93eb098759abd0d487d24"
EXPECTED_OPD_SIZE = "0x280578"
CLOUDY_DAY_FOG = (245, 235, 224)
PROBE_MAGENTA = (255, 0, 255)
CLEAR_MARKER = re.compile(
    r"^OPENMW_PS3_WP1123_CLEAR_BACKGROUND_PROBE schema=1 diagnostic=1 "
    r"clear_rgb=255,0,255 fog_state_preserved=1 atmosphere_state_preserved=1 "
    r"terrain_radius=1 same_residency=1 release_default=0$",
    re.MULTILINE,
)


def exact_color_metrics(run: dict[str, object]) -> dict[str, object]:
    width = int(run["width"])
    height = int(run["height"])
    data = run["pixels"]
    pixels = list(zip(data[0::3], data[1::3], data[2::3]))
    counts = Counter(pixels)

    def rows_for(color: tuple[int, int, int]) -> list[int]:
        return [
            y
            for y in range(height)
            if sum(pixel == color for pixel in pixels[y * width : (y + 1) * width]) > 100
        ]

    fog_rows = rows_for(CLOUDY_DAY_FOG)
    magenta_rows = rows_for(PROBE_MAGENTA)
    return {
        "exact_cloudy_day_fog_pixels": counts[CLOUDY_DAY_FOG],
        "exact_magenta_pixels": counts[PROBE_MAGENTA],
        "fog_first_row": fog_rows[0] if fog_rows else None,
        "fog_last_row": fog_rows[-1] if fog_rows else None,
        "fog_row_span": fog_rows[-1] - fog_rows[0] + 1 if fog_rows else 0,
        "magenta_first_row": magenta_rows[0] if magenta_rows else None,
        "magenta_last_row": magenta_rows[-1] if magenta_rows else None,
        "magenta_row_span": (
            magenta_rows[-1] - magenta_rows[0] + 1 if magenta_rows else 0
        ),
    }


def summarize(
    run: dict[str, object],
    markers: dict[str, object],
    metrics: dict[str, object],
    colors: dict[str, object],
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
        "exact_color_metrics": colors,
        "maximum_exterior_residents": result.get("wp1120_maximum_exterior_residents"),
        "minimum_available_bytes": result.get("wp1120_minimum_available_bytes"),
        "ground_cover_activation_count": result.get("wp1120_ground_cover_activation_count"),
        "forbidden_distant_activation_count": result.get("wp1120_forbidden_distant_activation_count"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        "local_view_gate_passed": result.get("wp1121_wide_exterior_view_gate_passed"),
        "local_clear_probe_gate_passed": result.get("wp1123_clear_background_probe_gate_passed"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--probe", type=Path, default=DEFAULT_PROBE)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--probe-stage", type=Path, default=DEFAULT_PROBE_STAGE)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "reports/renderer/wp1123-clear-background-probe.json"
    )
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    probe = load_run(args.probe.resolve(strict=True))
    control_stage_root = args.control_stage.resolve(strict=True)
    probe_stage_root = args.probe_stage.resolve(strict=True)
    control_stage = json.loads((control_stage_root / "result.json").read_text(encoding="utf-8"))
    probe_stage = json.loads((probe_stage_root / "result.json").read_text(encoding="utf-8"))
    control_result = control["result"]
    probe_result = probe["result"]
    control_markers = marker_summary(control)
    probe_markers = marker_summary(probe)
    control_metrics = image_metrics(control)
    probe_metrics = image_metrics(probe)
    control_colors = exact_color_metrics(control)
    probe_colors = exact_color_metrics(probe)
    clear_markers = list(CLEAR_MARKER.finditer(probe["tty"]))
    control_cfg = (control_stage_root / "stage/USRDIR/openmw/openmw.cfg").read_text(
        encoding="utf-8"
    )
    control_memory = int(control_result.get("wp1120_minimum_available_bytes", 0))
    probe_memory = int(probe_result.get("wp1120_minimum_available_bytes", 0))
    control_fps = float(control_result.get("wp1055_sim_fps_average", 0.0))
    probe_fps = float(probe_result.get("wp1055_sim_fps_average", 0.0))

    checks = {
        "clear_only_stage_contract": (
            control_stage.get("work_package") == "WP-1121"
            and control_stage.get("wide_exterior_view_mode") == "marsh-view"
            and control_stage.get("wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
            and probe_stage.get("work_package") == "WP-1123"
            and probe_stage.get("background_clear_mode") == "constant-magenta"
            and probe_stage.get("clear_background_probe_enabled") is True
            and probe_stage.get("clear_background_probe_rgb") == [255, 0, 255]
            and probe_stage.get("original_fog_color_preserved_for_fog_state") is True
            and probe_stage.get("atmosphere_state_preserved") is True
            and probe_stage.get("exterior_active_grid_radius") == 1
            and probe_stage.get("same_ground_cover_residency_policy") is True
            and probe_stage.get("same_open_marsh_view") is True
            and probe_stage.get("same_eboot_pair") is False
        ),
        "known_good_probe_binary_shape": (
            probe_stage.get("wp1123_eboot_sha256") == PROBE_EBOOT_SHA256
            and probe_stage.get("wp1123_raw_openmw_sha256") == PROBE_RAW_SHA256
            and probe_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and probe_stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "only_staged_payload_change_is_eboot": (
            probe_stage.get("only_payload_changes_from_wp1121_marsh_source")
            == ["USRDIR/EBOOT.BIN"]
            and probe_stage.get("control_wp1121_eboot_sha256") == CONTROL_EBOOT_SHA256
        ),
        "clear_probe_marker_exact": len(clear_markers) == 1,
        "local_runtime_gates": (
            probe_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and probe_result.get("wp1120_distant_ground_cover_gate_passed") is True
            and probe_result.get("wp1121_wide_exterior_view_gate_passed") is True
            and probe_result.get("wp1123_clear_background_probe_gate_passed") is True
        ),
        "healthy_rpcs3_pair": healthy(control) and healthy(probe),
        "same_exact_marsh_target": (
            control_markers["mode"] == "marsh"
            and probe_markers["mode"] == "marsh"
            and control_markers["target_x"] == probe_markers["target_x"] == -10050.0
            and control_markers["target_y"] == probe_markers["target_y"] == -75850.0
        ),
        "same_bounded_world_policy_observed": (
            probe_result.get("wp1112_bounded_terrain_ring_record_count") == 1
            and probe_result.get("wp1112_grid_policy_record_count") == 1
            and probe_result.get("wp1112_exterior_residency_registration_count") == 9
            and control_result.get("wp1120_ground_cover_activation_count") == 34
            and probe_result.get("wp1120_ground_cover_activation_count") == 34
            and control_result.get("wp1120_forbidden_distant_activation_count") == 0
            and probe_result.get("wp1120_forbidden_distant_activation_count") == 0
        ),
        "panorama_pair_valid": (
            (control["width"], control["height"]) == (1280, 720)
            and (probe["width"], probe["height"]) == (1280, 720)
            and control["panorama_sha256"] != probe["panorama_sha256"]
        ),
        "cloudy_fog_color_matches_config": (
            "fallback=Weather_Cloudy_Fog_Day_Color,245,235,224" in control_cfg
            and control_colors["exact_cloudy_day_fog_pixels"] == 112_303
            and probe_stage.get("cloudy_day_fog_rgb") == [245, 235, 224]
            and probe_stage.get("control_exact_cloudy_fog_pixel_count") == 112_303
        ),
        "pale_band_replaced_by_exact_clear_color": (
            control_colors["exact_magenta_pixels"] == 0
            and probe_colors["exact_cloudy_day_fog_pixels"] == 0
            and probe_colors["exact_magenta_pixels"] == 112_524
            and control_colors["fog_first_row"] == probe_colors["magenta_first_row"] == 312
            and control_colors["fog_last_row"] == probe_colors["magenta_last_row"] == 425
            and control_colors["fog_row_span"] == probe_colors["magenta_row_span"] == 114
            and abs(
                probe_colors["exact_magenta_pixels"]
                - control_colors["exact_cloudy_day_fog_pixels"]
            )
            <= 1_000
        ),
        "sky_output_preserved": (
            abs(probe_metrics["sky_pixels"] - control_metrics["sky_pixels"]) <= 1_000
        ),
        "near_world_output_preserved": (
            control_metrics["bottom_quarter_dark_world_pixels"] >= 200_000
            and probe_metrics["bottom_quarter_dark_world_pixels"] >= 200_000
        ),
        "memory_and_performance_bounded": (
            control_memory >= 8 * 1024 * 1024
            and probe_memory >= 8 * 1024 * 1024
            and control_fps >= 30.0
            and probe_fps >= 30.0
            and probe_result.get("fatal_lines") == 0
            and probe_result.get("cell_enomem_lines") == 0
            and probe_result.get("wp1055_std_bad_alloc_count") == 0
        ),
        "diagnostic_not_promoted": (
            probe_stage.get("diagnostic_only") is True
            and probe_stage.get("release_behavior_promoted") is False
            and probe_stage.get("production_behavior_changed") is False
        ),
        "claims_remain_open": (
            probe_stage.get("broad_world_complete") is False
            and probe_stage.get("single_player_start_to_visible_world_gate_complete") is False
            and probe_stage.get("tes3mp_start_to_visible_world_gate_complete") is False
            and probe_stage.get("physical_ps3_evidence") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1123",
        "passed": all(checks.values()),
        "classification": "pale_horizon_is_exposed_camera_clear_buffer_not_fogged_geometry",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "control_eboot_sha256": CONTROL_EBOOT_SHA256,
        "probe_eboot_sha256": PROBE_EBOOT_SHA256,
        "probe_raw_openmw_sha256": PROBE_RAW_SHA256,
        "ps3_opd_size_hex": EXPECTED_OPD_SIZE,
        "unsafe_extra_function_descriptors": 0,
        "control": summarize(
            control, control_markers, control_metrics, control_colors
        ),
        "probe": summarize(probe, probe_markers, probe_metrics, probe_colors),
        "minimum_available_byte_delta": probe_memory - control_memory,
        "simulation_fps_delta": probe_fps - control_fps,
        "pale_horizon_clear_buffer_owned": True,
        "pale_horizon_fogged_geometry_owned": False,
        "pale_horizon_atmosphere_geometry_owned": False,
        "transparent_water_inherits_clear_background": True,
        "clear_background_visibility_is_itself_incorrect_proven": False,
        "missing_opaque_coverage_root_cause_proven": False,
        "expected_reference_world_complete": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "cold_compile_evidence": "reports/runtime/wp1123-base-morrowind-clear-background-probe-v1-rpcs3-0001",
        "accepted_evidence": "reports/runtime/wp1123-base-morrowind-clear-background-probe-v1-rpcs3-0002",
        "accepted_evidence_terminated_after_durable_marker": True,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "compare_the_same_camera_against_desktop_openmw_or_classify_which_opaque_world_or_sky_coverage_is_expected_in_the_clear_band",
    }
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1123_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"fog={control_colors['exact_cloudy_day_fog_pixels']} "
        f"magenta={probe_colors['exact_magenta_pixels']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
