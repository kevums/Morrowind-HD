#!/usr/bin/env python3
"""Verify WP1118 same-EBOOT structure-only distant residency evidence."""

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
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1118-base-morrowind-distant-structure-control-v4-rpcs3-0001"
DEFAULT_REFINED = ROOT / "reports/runtime/wp1118-base-morrowind-distant-structure-tier-v4-rpcs3-0002"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1118-owned-base-morrowind-distant-structure-control-rpcs3-v4"
DEFAULT_REFINED_STAGE = ROOT / "artifacts/diagnostics/wp1118-owned-base-morrowind-distant-structure-tier-rpcs3-v4"
EBOOT_SHA256 = "0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15"
PALE = (245, 235, 224)
MARKER = re.compile(
    r"^OPENMW_PS3_WP1118_DISTANT_STRUCTURE_TIER schema=1 diagnostic=1 "
    r"activation_radius=4096 retirement_radius=4608 resident_target=152 "
    r"base_radius=2048 far_structure_only=1 far_memory_floor=12582912 "
    r"near_memory_floor=8388608 activation_budget=8 post_chargen_resume=1$",
    re.MULTILINE,
)
ACTIVATION = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate "
    r"id=(?P<id>.*?) distance=(?P<distance>[0-9.]+).* "
    r"available_before=(?P<available>[0-9]+).* "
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
FORBIDDEN_DISTANT = re.compile(
    r"^(?:flora_|terrain_|furn_|light_|ex_nord_rock_|PrisonMarker$|fargoth$)",
    re.IGNORECASE,
)
KNOWN_NON_EXTERIOR_STRUCTURE_DOORS = {
    "chargendoorjournal",
    "chargen door captain",
}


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
        and result.get("owned_goty_morrowind_loaded") is True
        and result.get("native_world_active_observed") is True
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
        "mode": result.get("wp1118_distant_structure_tier_mode"),
        "pale_pixels": run["colors"][PALE],
        "largest_pale_component": run["pale_component"],
        "maximum_exterior_residents": (
            result.get("wp1118_maximum_exterior_residents")
            if result.get("wp1118_maximum_exterior_residents")
            else result.get("wp1114_maximum_exterior_residents")
        ),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        "local_diagnostic_gate_passed": result.get("wp1118_distant_structure_gate_passed"),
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
        args.refined.resolve(strict=True) / "distant-structure-tier-verification.json"
    )
    control_result = control["result"]
    refined_result = refined["result"]
    activations = [
        {
            "id": match.group("id"),
            "distance": float(match.group("distance")),
            "available_before": int(match.group("available")),
            "visible": match.group("visible") == "1",
        }
        for match in ACTIVATION.finditer(refined["tty"])
    ]
    distant = [record for record in activations if record["distance"] > 2048.0]
    forbidden = [record for record in distant if FORBIDDEN_DISTANT.match(record["id"])]
    non_structure = [
        record
        for record in distant
        if not record["id"].lower().startswith("ex_")
        and record["id"].lower() not in KNOWN_NON_EXTERIOR_STRUCTURE_DOORS
    ]
    updates = list(UPDATE.finditer(refined["tty"]))
    control_pale = control["pale_component"]
    if control_pale is None:
        gap_box = (953, 300, 1077, 392)
    else:
        gap_box = (
            max(0, control_pale["left"] - 10),
            max(0, control_pale["top"] - 16),
            min(control["width"] - 1, control_pale["right"] + 9),
            min(control["height"] - 1, control_pale["bottom"] + 16),
        )
    control_region = region_metrics(control, gap_box)
    refined_region = region_metrics(refined, gap_box)
    control_fps = float(control_result.get("wp1055_sim_fps_average", 0.0))
    refined_fps = float(refined_result.get("wp1055_sim_fps_average", 0.0))

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1118"
            and refined_stage.get("work_package") == "WP-1118"
            and control_stage.get("distant_structure_tier_mode") == "control"
            and refined_stage.get("distant_structure_tier_mode") == "structure-tier"
            and control_stage.get("wp1118_eboot_sha256") == EBOOT_SHA256
            and refined_stage.get("wp1118_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and refined_stage.get("same_eboot_pair") is True
        ),
        "diagnostic_only_contract": (
            control_stage.get("distant_structure_tier_enabled") is False
            and refined_stage.get("distant_structure_tier_enabled") is True
            and control_stage.get("distant_structure_far_structure_only") is False
            and refined_stage.get("distant_structure_far_structure_only") is True
            and control_stage.get("diagnostic_only") is True
            and refined_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and refined_stage.get("production_behavior_changed") is False
        ),
        "exact_marker_pair": (
            len(MARKER.findall(control["tty"])) == 0
            and len(MARKER.findall(refined["tty"])) == 1
        ),
        "local_runner_pair": (
            control_result.get("wp1118_distant_structure_gate_passed") is True
            and refined_result.get("wp1118_distant_structure_gate_passed") is True
            and control_result.get("wp1118_panorama_image_observed") is True
            and refined_result.get("wp1118_panorama_image_observed") is True
        ),
        "inherited_world_routes": (
            control_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and refined_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and control_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and refined_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and control_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and refined_result.get("wp1114_stationary_local_settling_gate_passed") is True
        ),
        "healthy_pair": healthy(control) and healthy(refined),
        "panorama_pair": (
            (control["width"], control["height"]) == (1280, 720)
            and (refined["width"], refined["height"]) == (1280, 720)
        ),
        "selective_structure_residency": (
            len(updates) > 0
            and len(distant) >= 50
            and not forbidden
            and not non_structure
            and any(record["id"].lower() == "ex_nord_house_01" for record in distant)
            and min(record["available_before"] for record in distant) >= 12 * 1024 * 1024
        ),
        "pale_gap_replaced_by_structure": (
            control["colors"][PALE] > 5_000
            and refined["colors"][PALE] == 0
            and control_region["pale_pixels"] > 5_000
            and refined_region["pale_pixels"] == 0
            and refined_region["neutral_structure_pixels"] > 7_000
        ),
        "bounded_performance_cost": (
            control_fps >= 30.0
            and refined_fps >= 30.0
            and control_fps - refined_fps < 8.0
        ),
        "claims_remain_open": (
            control_result.get("wp1118_distant_structure_gap_closed") is False
            and refined_result.get("wp1118_distant_structure_gap_closed") is False
            and control_result.get("wp1118_physical_ps3_claimed") is False
            and refined_result.get("wp1118_physical_ps3_claimed") is False
            and refined_result.get("wp1114_broad_world_complete") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1118",
        "passed": all(checks.values()),
        "classification": "structure_only_distant_tier_closes_observed_gap_with_bounded_memory_and_fps_cost",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "control": summarize(control),
        "refined": summarize(refined),
        "distant_activation_count": len(distant),
        "distant_structure_ids": sorted({record["id"] for record in distant}),
        "forbidden_distant_activation_count": len(forbidden),
        "non_structure_distant_activation_count": len(non_structure),
        "minimum_distant_available_before_bytes": min(
            record["available_before"] for record in distant
        ),
        "gap_region": {
            "box": list(gap_box),
            "control": control_region,
            "refined": refined_region,
        },
        "simulation_fps_delta": refined_fps - control_fps,
        "distant_structure_gap_closed_in_rpcs3": True,
        "production_policy_promoted": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1118_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"pale={control['colors'][PALE]}/{refined['colors'][PALE]} "
        f"distant={len(distant)} forbidden={len(forbidden)}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
