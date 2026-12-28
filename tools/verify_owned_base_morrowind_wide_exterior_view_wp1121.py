#!/usr/bin/env python3
"""Verify the WP1121 same-EBOOT town/marsh exterior-view evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

try:
    from verify_owned_base_morrowind_water_coverage_wp1115 import read_ppm, sha256_file
except ModuleNotFoundError:
    from tools.verify_owned_base_morrowind_water_coverage_wp1115 import read_ppm, sha256_file


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1121-base-morrowind-town-view-control-v1-rpcs3-0002"
DEFAULT_REFINED = ROOT / "reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-town-view-control-rpcs3-v1"
DEFAULT_REFINED_STAGE = ROOT / "artifacts/diagnostics/wp1121-owned-base-morrowind-marsh-view-rpcs3-v1"
EBOOT_SHA256 = "7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325"
RAW_SHA256 = "b31f8c55f5d87d68625433b2c91ad74d1d9cfc06ef381189cf898bcf640483dc"
EXPECTED_OPD_SIZE = "0x280578"
VIEW_MARKER = re.compile(
    r"^OPENMW_PS3_WP1121_WIDE_EXTERIOR_VIEW schema=1 "
    r"mode=(?P<mode>town-control|marsh) target_x=(?P<x>-?[0-9]+\.[0-9]+) "
    r"target_y=(?P<y>-?[0-9]+\.[0-9]+) same_route=1 same_residency=1 "
    r"ordinary_controller_yaw=1 direct_camera_write=0$",
    re.MULTILINE,
)
READY_MARKER = re.compile(
    r"^OPENMW_PS3_WP1092_SEYDA_NEEN_PANORAMA_READBACK_READY schema=1 marker_written=1 "
    r"x=(?P<x>-?[0-9]+\.[0-9]+) y=(?P<y>-?[0-9]+\.[0-9]+) "
    r"z=(?P<z>-?[0-9]+\.[0-9]+) yaw=(?P<yaw>-?[0-9]+\.[0-9]+) "
    r"pitch=(?P<pitch>-?[0-9]+\.[0-9]+) target_x=(?P<target_x>-?[0-9]+\.[0-9]+) "
    r"target_y=(?P<target_y>-?[0-9]+\.[0-9]+)$",
    re.MULTILINE,
)


def load_run(path: Path) -> dict[str, object]:
    result_path = path / "result.json"
    tty_path = path / "TTY.log"
    panorama_path = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    width, height, pixels = read_ppm(panorama_path)
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "width": width,
        "height": height,
        "pixels": pixels,
        "result_sha256": sha256_file(result_path),
        "tty_sha256": sha256_file(tty_path),
        "panorama_sha256": sha256_file(panorama_path),
    }


def healthy(run: dict[str, object]) -> bool:
    result = run["result"]
    return (
        result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("wp1055_std_bad_alloc_count") == 0
        and result.get("owned_goty_morrowind_loaded") is True
        and result.get("native_world_active_observed") is True
        and result.get("native_world_presented") is True
    )


def marker_summary(run: dict[str, object]) -> dict[str, object]:
    view = list(VIEW_MARKER.finditer(run["tty"]))
    ready = list(READY_MARKER.finditer(run["tty"]))
    return {
        "view_count": len(view),
        "ready_count": len(ready),
        "mode": view[0].group("mode") if len(view) == 1 else None,
        "target_x": float(view[0].group("x")) if len(view) == 1 else None,
        "target_y": float(view[0].group("y")) if len(view) == 1 else None,
        "ready_target_x": float(ready[0].group("target_x")) if len(ready) == 1 else None,
        "ready_target_y": float(ready[0].group("target_y")) if len(ready) == 1 else None,
        "yaw": float(ready[0].group("yaw")) if len(ready) == 1 else None,
    }


def image_metrics(run: dict[str, object]) -> dict[str, object]:
    width = int(run["width"])
    height = int(run["height"])
    data = run["pixels"]
    pixels = list(zip(data[0::3], data[1::3], data[2::3]))

    def is_sky(pixel: tuple[int, int, int]) -> bool:
        red, green, blue = pixel
        return 100 <= red <= 135 and 140 <= green <= 175 and 195 <= blue <= 230

    def is_pale(pixel: tuple[int, int, int]) -> bool:
        red, green, blue = pixel
        return red >= 220 and green >= 210 and blue >= 195

    def is_dark_world(pixel: tuple[int, int, int]) -> bool:
        return sum(pixel) < 300

    sky = sum(is_sky(pixel) for pixel in pixels)
    pale = sum(is_pale(pixel) for pixel in pixels)
    dark = sum(is_dark_world(pixel) for pixel in pixels)
    bottom_quarter = pixels[width * height * 3 // 4 :]
    bottom_dark = sum(is_dark_world(pixel) for pixel in bottom_quarter)
    pale_rows = [
        sum(is_pale(pixel) for pixel in pixels[y * width : (y + 1) * width])
        for y in range(height)
    ]
    significant_pale_rows = [index for index, count in enumerate(pale_rows) if count > 100]
    return {
        "pixels": len(pixels),
        "sky_pixels": sky,
        "pale_horizon_pixels": pale,
        "dark_world_pixels": dark,
        "bottom_quarter_dark_world_pixels": bottom_dark,
        "pale_horizon_first_row": significant_pale_rows[0] if significant_pale_rows else None,
        "pale_horizon_last_row": significant_pale_rows[-1] if significant_pale_rows else None,
        "pale_horizon_row_span": (
            significant_pale_rows[-1] - significant_pale_rows[0] + 1
            if significant_pale_rows
            else 0
        ),
    }


def summarize(run: dict[str, object], markers: dict[str, object], metrics: dict[str, object]) -> dict[str, object]:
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
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--refined", type=Path, default=DEFAULT_REFINED)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--refined-stage", type=Path, default=DEFAULT_REFINED_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    refined = load_run(args.refined.resolve(strict=True))
    control_stage = json.loads(
        (args.control_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8")
    )
    refined_stage = json.loads(
        (args.refined_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8")
    )
    output = args.output or (
        args.refined.resolve(strict=True) / "wide-exterior-view-verification.json"
    )
    control_result = control["result"]
    refined_result = refined["result"]
    control_markers = marker_summary(control)
    refined_markers = marker_summary(refined)
    control_metrics = image_metrics(control)
    refined_metrics = image_metrics(refined)
    control_fps = float(control_result.get("wp1055_sim_fps_average", 0.0))
    refined_fps = float(refined_result.get("wp1055_sim_fps_average", 0.0))

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1121"
            and refined_stage.get("work_package") == "WP-1121"
            and control_stage.get("wide_exterior_view_mode") == "town-control"
            and refined_stage.get("wide_exterior_view_mode") == "marsh-view"
            and control_stage.get("wp1121_eboot_sha256") == EBOOT_SHA256
            and refined_stage.get("wp1121_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and refined_stage.get("same_eboot_pair") is True
        ),
        "known_good_binary_shape": (
            control_stage.get("wp1121_raw_openmw_sha256") == RAW_SHA256
            and refined_stage.get("wp1121_raw_openmw_sha256") == RAW_SHA256
            and control_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and refined_stage.get("ps3_opd_size_hex") == EXPECTED_OPD_SIZE
            and control_stage.get("unsafe_extra_function_descriptors") == 0
            and refined_stage.get("unsafe_extra_function_descriptors") == 0
        ),
        "diagnostic_contract": (
            control_stage.get("diagnostic_only") is True
            and refined_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and refined_stage.get("production_behavior_changed") is False
            and control_stage.get("same_panorama_route") is True
            and refined_stage.get("same_panorama_route") is True
            and control_stage.get("same_ground_cover_residency_policy") is True
            and refined_stage.get("same_ground_cover_residency_policy") is True
        ),
        "exact_town_target": (
            control_markers["view_count"] == 1
            and control_markers["ready_count"] == 1
            and control_markers["mode"] == "town-control"
            and control_markers["target_x"] == -10453.0
            and control_markers["target_y"] == -71858.0
            and control_markers["ready_target_x"] == -10453.0
            and control_markers["ready_target_y"] == -71858.0
        ),
        "exact_marsh_target": (
            refined_markers["view_count"] == 1
            and refined_markers["ready_count"] == 1
            and refined_markers["mode"] == "marsh"
            and refined_markers["target_x"] == -10050.0
            and refined_markers["target_y"] == -75850.0
            and refined_markers["ready_target_x"] == -10050.0
            and refined_markers["ready_target_y"] == -75850.0
        ),
        "view_direction_changed": (
            control_markers["yaw"] is not None
            and refined_markers["yaw"] is not None
            and abs(float(control_markers["yaw"]) - float(refined_markers["yaw"])) > 1.5
        ),
        "local_runner_pair": (
            control_result.get("wp1121_wide_exterior_view_gate_passed") is True
            and refined_result.get("wp1121_wide_exterior_view_gate_passed") is True
            and control_result.get("wp1121_panorama_image_observed") is True
            and refined_result.get("wp1121_panorama_image_observed") is True
        ),
        "healthy_pair": healthy(control) and healthy(refined),
        "same_ground_cover_policy_observed": (
            control_result.get("wp1120_ground_cover_activation_count") >= 30
            and refined_result.get("wp1120_ground_cover_activation_count") >= 30
            and control_result.get("wp1120_forbidden_distant_activation_count") == 0
            and refined_result.get("wp1120_forbidden_distant_activation_count") == 0
            and control_result.get("wp1120_distant_ground_cover_gate_passed") is True
            and refined_result.get("wp1120_distant_ground_cover_gate_passed") is True
        ),
        "panorama_pair_is_distinct": (
            (control["width"], control["height"]) == (1280, 720)
            and (refined["width"], refined["height"]) == (1280, 720)
            and control["panorama_sha256"] != refined["panorama_sha256"]
        ),
        "marsh_view_is_open": refined_metrics["sky_pixels"] >= 350_000,
        "near_world_geometry_and_land_are_visible": (
            refined_metrics["dark_world_pixels"] >= 300_000
            and refined_metrics["bottom_quarter_dark_world_pixels"] >= 180_000
        ),
        "pale_horizon_discontinuity_is_present": (
            refined_metrics["pale_horizon_pixels"] >= 100_000
            and refined_metrics["pale_horizon_row_span"] >= 100
        ),
        "memory_and_performance_bounded": (
            int(control_result.get("wp1120_minimum_available_bytes", 0)) >= 8 * 1024 * 1024
            and int(refined_result.get("wp1120_minimum_available_bytes", 0)) >= 8 * 1024 * 1024
            and control_fps >= 30.0
            and refined_fps >= 30.0
        ),
        "claims_remain_open": (
            control_stage.get("broad_world_complete") is False
            and refined_stage.get("broad_world_complete") is False
            and control_stage.get("single_player_start_to_visible_world_gate_complete") is False
            and refined_stage.get("single_player_start_to_visible_world_gate_complete") is False
            and control_stage.get("tes3mp_start_to_visible_world_gate_complete") is False
            and refined_stage.get("tes3mp_start_to_visible_world_gate_complete") is False
            and control_stage.get("physical_ps3_evidence") is False
            and refined_stage.get("physical_ps3_evidence") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1121",
        "passed": all(checks.values()),
        "classification": "open_marsh_confirms_near_land_and_geometry_but_exposes_sparse_distant_scenery_and_pale_horizon_discontinuity",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "raw_openmw_sha256": RAW_SHA256,
        "ps3_opd_size_hex": EXPECTED_OPD_SIZE,
        "unsafe_extra_function_descriptors": 0,
        "control": summarize(control, control_markers, control_metrics),
        "refined": summarize(refined, refined_markers, refined_metrics),
        "simulation_fps_delta": refined_fps - control_fps,
        "near_terrain_visible_in_rpcs3": True,
        "shoreline_visible_in_rpcs3": True,
        "water_visible_in_rpcs3": True,
        "ship_and_dock_geometry_visible_in_rpcs3": True,
        "expected_distant_scenery_density_present": False,
        "pale_horizon_discontinuity_present": True,
        "pale_horizon_root_cause_proven": False,
        "land_generation_blank": False,
        "distant_reference_visibility_complete": False,
        "production_policy_promoted": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "cold_compile_timeout_classified": True,
        "cold_compile_evidence": "reports/runtime/wp1121-base-morrowind-town-view-control-v1-rpcs3-0001",
        "accepted_evidence_terminated_after_durable_marker": True,
        "runner_peaceful_shutdown_required_for_this_classification": False,
        "next_candidate": "separate_distant_reference_submission_from_pale_horizon_or_fog_continuity_using_the_same_open_marsh_view",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1121_VERIFY passed={int(report['passed'])} checks={report['checks_passed']}/{report['checks_total']} "
        f"yaw={control_markers['yaw']}/{refined_markers['yaw']} "
        f"marsh_dark={refined_metrics['dark_world_pixels']} pale={refined_metrics['pale_horizon_pixels']}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
