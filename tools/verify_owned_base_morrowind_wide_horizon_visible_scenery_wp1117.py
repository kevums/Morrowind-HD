#!/usr/bin/env python3
"""Verify WP1117 same-EBOOT distant-scenery ownership evidence."""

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
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1117-base-morrowind-wide-horizon-control-rpcs3-0001"
DEFAULT_EXPANDED = ROOT / "reports/runtime/wp1117-base-morrowind-wide-horizon-visible-scenery-rpcs3-0001"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1117-owned-base-morrowind-wide-horizon-control-rpcs3-v1"
DEFAULT_EXPANDED_STAGE = ROOT / "artifacts/diagnostics/wp1117-owned-base-morrowind-wide-horizon-visible-scenery-rpcs3-v1"
EBOOT_SHA256 = "4c0b6a6d3cff1d8e8185f4abccf15b2dbb95a019cc884187f6953adbfc16986e"
PALE = (245, 235, 224)
MARKER = re.compile(
    r"^OPENMW_PS3_WP1117_WIDE_HORIZON_VISIBLE_SCENERY schema=1 "
    r"diagnostic=1 activation_radius=4096 retirement_radius=4608 "
    r"resident_target=160 base_radius=2048 extended_visible_only=1 "
    r"activation_budget=8 memory_floor=8388608 post_chargen_resume=1$",
    re.MULTILINE,
)
ACTIVATION = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate "
    r"id=(?P<id>[^ ]+) distance=(?P<distance>[0-9.]+).* "
    r"visible_scenery=(?P<visible>[01]) populated_exterior=1$",
    re.MULTILINE,
)
UPDATE = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 "
    r"activation_radius=4096\.0 retirement_radius=4608\.0 .* "
    r"residents=(?P<residents>[0-9]+).* memory_blocked=(?P<blocked>[01]) .* "
    r"after_available=(?P<available>[0-9]+).*$",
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
        "pixels": pixels,
        "colors": colors,
        "pale_component": largest_component(color_indices(pixels, PALE), width, height),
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
    )


def region_metrics(run: dict[str, object], box: tuple[int, int, int, int]) -> dict[str, int]:
    left, top, right, bottom = box
    pixels = run["pixels"]
    width = run["width"]
    colors = []
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            offset = (y * width + x) * 3
            colors.append(tuple(pixels[offset : offset + 3]))
    return {
        "pixels": len(colors),
        "pale_pixels": colors.count(PALE),
        "dark_geometry_pixels": sum(max(color) < 128 for color in colors),
        "neutral_structure_pixels": sum(
            abs(color[0] - color[1]) < 25
            and abs(color[1] - color[2]) < 25
            and 60 <= sum(color) / 3 <= 210
            for color in colors
        ),
    }


def summarize(run: dict[str, object]) -> dict[str, object]:
    result = run["result"]
    return {
        "evidence": str(run["path"].relative_to(ROOT)).replace("\\", "/"),
        "result_sha256": run["result_sha256"],
        "tty_sha256": run["tty_sha256"],
        "panorama_sha256": run["panorama_sha256"],
        "mode": result.get("wp1117_wide_horizon_visible_scenery_mode"),
        "pale_pixels": run["colors"][PALE],
        "largest_pale_component": run["pale_component"],
        "maximum_exterior_residents": (
            result.get("wp1117_maximum_exterior_residents")
            if result.get("wp1117_maximum_exterior_residents")
            else result.get("wp1114_maximum_exterior_residents")
        ),
        "memory_blocked_update_count": result.get("wp1117_memory_blocked_update_count"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        "local_diagnostic_gate_passed": result.get("wp1117_wide_horizon_gate_passed"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--expanded", type=Path, default=DEFAULT_EXPANDED)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--expanded-stage", type=Path, default=DEFAULT_EXPANDED_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control = load_run(args.control.resolve(strict=True))
    expanded = load_run(args.expanded.resolve(strict=True))
    control_stage = json.loads((args.control_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    expanded_stage = json.loads((args.expanded_stage.resolve(strict=True) / "result.json").read_text(encoding="utf-8"))
    output = args.output or args.expanded.resolve(strict=True) / "wide-horizon-visible-scenery-verification.json"
    control_result = control["result"]
    expanded_result = expanded["result"]
    activations = [
        {
            "id": match.group("id"),
            "distance": float(match.group("distance")),
            "visible": match.group("visible") == "1",
        }
        for match in ACTIVATION.finditer(expanded["tty"])
    ]
    distant = [record for record in activations if record["distance"] > 2048.0]
    distant_structures = [
        record for record in distant if record["id"].lower().startswith("ex_")
    ]
    updates = list(UPDATE.finditer(expanded["tty"]))
    positive_available = [
        int(match.group("available")) for match in updates
        if int(match.group("available")) > 0
    ]
    control_pale = control["pale_component"]
    if control_pale is None:
        gap_box = (954, 300, 1080, 520)
    else:
        gap_box = (
            max(0, control_pale["left"] - 10),
            max(0, control_pale["top"] - 16),
            min(control["width"] - 1, control_pale["right"] + 9),
            min(control["height"] - 1, control_pale["bottom"] + 16),
        )
    control_region = region_metrics(control, gap_box)
    expanded_region = region_metrics(expanded, gap_box)

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1117"
            and expanded_stage.get("work_package") == "WP-1117"
            and control_stage.get("wide_horizon_visible_scenery_mode") == "control"
            and expanded_stage.get("wide_horizon_visible_scenery_mode") == "expanded"
            and control_stage.get("wp1117_eboot_sha256") == EBOOT_SHA256
            and expanded_stage.get("wp1117_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and expanded_stage.get("same_eboot_pair") is True
        ),
        "diagnostic_only_contract": (
            control_stage.get("wide_horizon_visible_scenery_enabled") is False
            and expanded_stage.get("wide_horizon_visible_scenery_enabled") is True
            and control_stage.get("diagnostic_only") is True
            and expanded_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and expanded_stage.get("production_behavior_changed") is False
        ),
        "exact_marker_pair": (
            len(MARKER.findall(control["tty"])) == 0
            and len(MARKER.findall(expanded["tty"])) == 1
        ),
        "local_runner_pair": (
            control_result.get("wp1117_wide_horizon_gate_passed") is True
            and expanded_result.get("wp1117_wide_horizon_gate_passed") is True
            and control_result.get("wp1117_panorama_image_observed") is True
            and expanded_result.get("wp1117_panorama_image_observed") is True
        ),
        "inherited_world_routes": (
            control_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and expanded_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and control_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and expanded_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and control_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and expanded_result.get("wp1114_stationary_local_settling_gate_passed") is True
        ),
        "healthy_pair": healthy(control) and healthy(expanded),
        "panorama_pair": (
            (control["width"], control["height"]) == (1280, 720)
            and (expanded["width"], expanded["height"]) == (1280, 720)
        ),
        "expanded_residency_reached_gap_owner": (
            control_result.get("wp1114_maximum_exterior_residents") == 128
            and expanded_result.get("wp1117_maximum_exterior_residents") == 157
            and len(distant) >= 60
            and len(distant_structures) >= 20
            and any(record["id"].lower() == "ex_nord_house_01" for record in distant)
        ),
        "pale_gap_replaced_by_geometry": (
            control["colors"][PALE] > 8_000
            and expanded["colors"][PALE] == 0
            and control_region["pale_pixels"] > 5_000
            and expanded_region["pale_pixels"] == 0
            and expanded_region["neutral_structure_pixels"] > 7_000
        ),
        "broad_policy_is_memory_heavy": (
            expanded_result.get("wp1117_memory_blocked_update_count", 0) > 0
            and positive_available
            and min(positive_available) < 8 * 1024 * 1024
        ),
        "claims_remain_open": (
            control_result.get("wp1117_wide_horizon_gap_closed") is False
            and expanded_result.get("wp1117_wide_horizon_gap_closed") is False
            and control_result.get("wp1117_physical_ps3_claimed") is False
            and expanded_result.get("wp1117_physical_ps3_claimed") is False
            and expanded_result.get("wp1114_broad_world_complete") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1117",
        "passed": all(checks.values()),
        "classification": "distant_visible_scenery_owns_pale_horizon_gap_but_broad_expansion_is_memory_heavy",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "control": summarize(control),
        "expanded": summarize(expanded),
        "distant_activation_count": len(distant),
        "distant_structural_activation_count": len(distant_structures),
        "distant_structural_ids": sorted({record["id"] for record in distant_structures}),
        "minimum_reported_available_bytes": min(positive_available),
        "gap_region": {
            "box": list(gap_box),
            "control": control_region,
            "expanded": expanded_region,
        },
        "distant_scenery_gap_owner_confirmed": True,
        "broad_4096_policy_production_ready": False,
        "broad_world_complete": False,
        "single_player_session_complete": False,
        "physical_ps3_evidence": False,
        "next_candidate": "extend_only_exterior_structures_beyond_2048_units_with_memory_guard",
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1117_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"pale={control['colors'][PALE]}/{expanded['colors'][PALE]} "
        f"distant={len(distant)} structural={len(distant_structures)}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
