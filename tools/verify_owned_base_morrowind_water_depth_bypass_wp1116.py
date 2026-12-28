#!/usr/bin/env python3
"""Verify WP1116 same-EBOOT water depth-bypass classification evidence."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

try:
    from verify_owned_base_morrowind_water_coverage_wp1115 import (
        color_indices,
        largest_component,
        read_ppm,
        sha256_file,
    )
except ModuleNotFoundError:
    from tools.verify_owned_base_morrowind_water_coverage_wp1115 import (
        color_indices,
        largest_component,
        read_ppm,
        sha256_file,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1116-base-morrowind-water-depth-control-rpcs3-0001"
DEFAULT_BYPASS = ROOT / "reports/runtime/wp1116-base-morrowind-water-depth-bypass-rpcs3-0001"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1116-owned-base-morrowind-water-depth-control-rpcs3-v1"
DEFAULT_BYPASS_STAGE = ROOT / "artifacts/diagnostics/wp1116-owned-base-morrowind-water-depth-bypass-rpcs3-v1"
EBOOT_SHA256 = "ecca18063a13cb4bf5285155a5edc4afac693a396a751c75e4a79baa5cc5afe4"
PALE = (245, 235, 224)
MAGENTA = (255, 0, 255)
MARKER = re.compile(
    r"^OPENMW_PS3_WP1116_WATER_DEPTH_BYPASS schema=1 diagnostic=1 "
    r"fragment=constant_magenta depth_test_source=1 depth_test_applied=0 "
    r"depth_write=0 geometry=\d+ indices=9600$",
    re.MULTILINE,
)


def load_run(path: Path) -> dict[str, object]:
    result_path = path / "result.json"
    tty_path = path / "TTY.log"
    panorama = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    width, height, pixels = read_ppm(panorama)
    colors = Counter(zip(pixels[0::3], pixels[1::3], pixels[2::3]))
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "width": width,
        "height": height,
        "colors": colors,
        "pale_component": largest_component(
            color_indices(pixels, PALE), width, height
        ),
        "magenta_component": largest_component(
            color_indices(pixels, MAGENTA), width, height
        ),
        "result_sha256": sha256_file(result_path),
        "tty_sha256": sha256_file(tty_path),
        "panorama_sha256": sha256_file(panorama),
    }


def healthy(run: dict[str, object]) -> bool:
    result = run["result"]
    return (
        result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("wp1055_std_bad_alloc_count") == 0
        and result.get("wp1114_memory_blocked_update_count") == 0
    )


def summarize(run: dict[str, object]) -> dict[str, object]:
    result = run["result"]
    return {
        "evidence": str(run["path"].relative_to(ROOT)).replace("\\", "/"),
        "result_sha256": run["result_sha256"],
        "tty_sha256": run["tty_sha256"],
        "panorama_sha256": run["panorama_sha256"],
        "water_depth_mode": result.get("wp1116_water_depth_mode"),
        "water_depth_bypass_records": result.get(
            "wp1116_water_depth_bypass_record_count"
        ),
        "pale_pixels": run["colors"][PALE],
        "exact_magenta_pixels": run["colors"][MAGENTA],
        "largest_pale_component": run["pale_component"],
        "largest_magenta_component": run["magenta_component"],
        "maximum_exterior_residents": result.get("wp1114_maximum_exterior_residents"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--bypass", type=Path, default=DEFAULT_BYPASS)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--bypass-stage", type=Path, default=DEFAULT_BYPASS_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control_path = args.control.resolve(strict=True)
    bypass_path = args.bypass.resolve(strict=True)
    control_stage_path = args.control_stage.resolve(strict=True)
    bypass_stage_path = args.bypass_stage.resolve(strict=True)
    output = args.output or bypass_path / "water-depth-bypass-verification.json"
    control = load_run(control_path)
    bypass = load_run(bypass_path)
    control_stage = json.loads(
        (control_stage_path / "result.json").read_text(encoding="utf-8")
    )
    bypass_stage = json.loads(
        (bypass_stage_path / "result.json").read_text(encoding="utf-8")
    )
    control_result = control["result"]
    bypass_result = bypass["result"]
    control_pale = control["pale_component"]
    bypass_pale = bypass["pale_component"]
    bypass_magenta = bypass["magenta_component"]

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1116"
            and bypass_stage.get("work_package") == "WP-1116"
            and control_stage.get("water_depth_mode") == "control"
            and bypass_stage.get("water_depth_mode") == "depth-bypass"
            and control_stage.get("wp1116_eboot_sha256") == EBOOT_SHA256
            and bypass_stage.get("wp1116_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and bypass_stage.get("same_eboot_pair") is True
        ),
        "diagnostic_only_contract": (
            control_stage.get("water_depth_test_source") is True
            and bypass_stage.get("water_depth_test_source") is True
            and control_stage.get("water_depth_test_applied") is True
            and bypass_stage.get("water_depth_test_applied") is False
            and control_stage.get("water_depth_write_applied") is False
            and bypass_stage.get("water_depth_write_applied") is False
            and control_stage.get("diagnostic_only") is True
            and bypass_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and bypass_stage.get("production_behavior_changed") is False
        ),
        "exact_marker_pair": (
            len(MARKER.findall(control["tty"])) == 0
            and len(MARKER.findall(bypass["tty"])) == 1
        ),
        "accepted_runner_pair": (
            control_result.get("wp1061_gate_passed") is True
            and bypass_result.get("wp1061_gate_passed") is True
            and control_result.get("wp1116_water_depth_bypass_gate_passed") is True
            and bypass_result.get("wp1116_water_depth_bypass_gate_passed") is True
            and control_result.get("wp1116_water_depth_bypass_record_count") == 0
            and bypass_result.get("wp1116_water_depth_bypass_record_count") == 1
        ),
        "inherited_world_routes": (
            control_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and bypass_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and control_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and bypass_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and control_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and bypass_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and control_result.get("wp1114_maximum_exterior_residents") == 128
            and bypass_result.get("wp1114_maximum_exterior_residents") == 128
        ),
        "healthy_pair": healthy(control) and healthy(bypass),
        "panorama_pair": (
            (control["width"], control["height"]) == (1280, 720)
            and (bypass["width"], bypass["height"]) == (1280, 720)
            and control_result.get("wp1116_panorama_image_observed") is True
            and bypass_result.get("wp1116_panorama_image_observed") is True
        ),
        "water_transform_rasterizes_without_depth": (
            control["colors"][MAGENTA] == 0
            and bypass["colors"][MAGENTA] > 200_000
            and bypass_magenta is not None
            and bypass_magenta["top"] >= 400
            and bypass_magenta["bottom"] == 719
        ),
        "pale_gap_outside_water_projection": (
            control_pale is not None
            and bypass_pale is not None
            and control_pale["pixels"] > 5000
            and bypass_pale["pixels"] > 5000
            and bypass_magenta is not None
            and max(control_pale["bottom"], bypass_pale["bottom"])
                < bypass_magenta["top"]
        ),
        "claims_remain_open": (
            control_result.get("wp1116_water_depth_failure_classified") is False
            and bypass_result.get("wp1116_water_depth_failure_classified") is False
            and control_result.get("wp1116_physical_ps3_claimed") is False
            and bypass_result.get("wp1116_physical_ps3_claimed") is False
            and control_result.get("wp1114_broad_world_complete") is False
            and bypass_result.get("wp1114_broad_world_complete") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1116",
        "passed": all(checks.values()),
        "classification": "water_transform_rasterizes_below_pale_horizon_when_depth_is_bypassed",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "control": summarize(control),
        "depth_bypass": summarize(bypass),
        "water_geometry_transform_and_rasterization_valid": True,
        "production_depth_occludes_water_at_this_panorama": True,
        "production_depth_occlusion_proven_incorrect": False,
        "pale_gap_outside_visible_water_projection": True,
        "broad_world_complete": False,
        "single_player_session_complete": False,
        "physical_ps3_evidence": False,
        "next_candidate": "extend_memory_gated_visible_scenery_residency_beyond_2048_units",
    }
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        f"WP1116_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"magenta={control['colors'][MAGENTA]}/{bypass['colors'][MAGENTA]} "
        f"pale={control['colors'][PALE]}/{bypass['colors'][PALE]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
