#!/usr/bin/env python3
"""Verify the repeated WP1112 bounded exterior terrain-ring evidence."""

from __future__ import annotations

import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1112-base-morrowind-bounded-terrain-ring-rpcs3-0002"
DEFAULT_REPEAT = ROOT / "reports/runtime/wp1112-base-morrowind-bounded-terrain-ring-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1112-owned-base-morrowind-bounded-terrain-ring-rpcs3-v1"
EBOOT_SHA256 = "d8f3f971536f3b952ea6262501222f08e628b2f24ca4e83d93bd590c5e1ec8e0"
BLUE = (117, 160, 215)
BLANK = (245, 235, 224)
BLACK = (0, 0, 0)
EXPECTED_CELLS = {
    (-3, -10), (-3, -9), (-3, -8),
    (-2, -10), (-2, -9), (-2, -8),
    (-1, -10), (-1, -9), (-1, -8),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = (int(value) for value in parts[1].split())
    if len(parts[3]) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, parts[3]


def largest_component(
    pixels: bytes, width: int, color: tuple[int, int, int]
) -> dict[str, object]:
    remaining = {
        (index % width, index // width)
        for index, value in enumerate(zip(pixels[0::3], pixels[1::3], pixels[2::3]))
        if value == color
    }
    components: list[list[tuple[int, int]]] = []
    while remaining:
        pending = deque([remaining.pop()])
        component: list[tuple[int, int]] = []
        while pending:
            x, y = pending.pop()
            component.append((x, y))
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    pending.append(neighbor)
        components.append(component)
    largest = max(components, key=len)
    return {
        "component_count": len(components),
        "largest_pixels": len(largest),
        "largest_bbox": [
            min(x for x, _ in largest), min(y for _, y in largest),
            max(x for x, _ in largest), max(y for _, y in largest),
        ],
    }


def load_run(path: Path) -> dict[str, object]:
    result = json.loads((path / "result.json").read_text(encoding="utf-8-sig"))
    tty = (path / "TTY.log").read_text(encoding="utf-8", errors="replace")
    panorama = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    width, height, pixels = read_ppm(panorama)
    colors = Counter(zip(pixels[0::3], pixels[1::3], pixels[2::3]))
    residency = re.findall(
        r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REGISTER schema=1 "
        r"cell_x=(-?[0-9]+) cell_y=(-?[0-9]+) .* residents=([0-9]+) "
        r"dormant=([0-9]+) dynamic=1 .*$",
        tty,
        re.MULTILINE,
    )
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "panorama": panorama,
        "width": width,
        "height": height,
        "pixels": pixels,
        "colors": colors,
        "residency": [tuple(int(value) for value in record) for record in residency],
        "blank_component": largest_component(pixels, width, BLANK),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--repeat", type=Path, default=DEFAULT_REPEAT)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    repeat_path = args.repeat.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "bounded-terrain-ring-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    run = load_run(evidence)
    repeat = load_run(repeat_path)
    marker = re.compile(
        r"^OPENMW_PS3_WP1112_BOUNDED_TERRAIN_RING schema=1 release_default=1 "
        r"radius=1 active_cells=9 player_cell_initial_min=8 "
        r"player_cell_initial_max=20 neighbor_initial_refs=0 "
        r"dynamic_activation_radius=2048 dynamic_activation_budget=8 land_ring=1$",
        re.MULTILINE,
    )
    grid = re.compile(
        r"^OPENMW_PS3_EXTERIOR_GRID_POLICY schema=1 radius=1 player_x=-2 "
        r"player_y=-9 departing_interior=1 cache_trimmed=1 .*$",
        re.MULTILINE,
    )
    late = re.compile(r"^OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT .*$", re.MULTILINE)
    run_result = run["result"]
    repeat_result = repeat["result"]
    run_cells = {(x, y) for x, y, _, _ in run["residency"]}
    repeat_cells = {(x, y) for x, y, _, _ in repeat["residency"]}
    run_center = [record for record in run["residency"] if record[:2] == (-2, -9)]
    repeat_center = [record for record in repeat["residency"] if record[:2] == (-2, -9)]
    run_neighbors = [record for record in run["residency"] if record[:2] != (-2, -9)]
    repeat_neighbors = [record for record in repeat["residency"] if record[:2] != (-2, -9)]
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1112"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1112_eboot_sha256") == EBOOT_SHA256
            and stage.get("bounded_terrain_ring_release_default") is True
            and stage.get("exterior_active_grid_radius") == 1
            and stage.get("exterior_active_cell_capacity") == 9
            and stage.get("neighbor_cell_initial_references") == 0
            and stage.get("neighbor_land_enabled") is True
            and stage.get("atmosphere_late_reassert_preserved") is True
        ),
        "runtime_markers_repeat": (
            len(marker.findall(run["tty"])) == 1
            and len(marker.findall(repeat["tty"])) == 1
            and len(grid.findall(run["tty"])) == 1
            and len(grid.findall(repeat["tty"])) == 1
            and len(late.findall(run["tty"])) == 1
            and len(late.findall(repeat["tty"])) == 1
        ),
        "bounded_residency_repeat": (
            run_cells == EXPECTED_CELLS
            and repeat_cells == EXPECTED_CELLS
            and len(run_center) == 1 and run_center[0][2] == 20
            and len(repeat_center) == 1 and repeat_center[0][2] == 20
            and len(run_neighbors) == 8 and all(record[2] == 0 for record in run_neighbors)
            and len(repeat_neighbors) == 8 and all(record[2] == 0 for record in repeat_neighbors)
        ),
        "terrain_ring_submitted_repeat": (
            run_result.get("wp1093_terrain_base_submitted") == 31
            and repeat_result.get("wp1093_terrain_base_submitted") == 31
            and run_result.get("wp1096_terrain_lighted_draw_count") == 32
            and repeat_result.get("wp1096_terrain_lighted_draw_count") == 32
        ),
        "accepted_route_repeat": (
            run_result.get("wp1061_gate_passed") is True
            and repeat_result.get("wp1061_gate_passed") is True
            and run_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and repeat_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and run_result.get("wp1112_panorama_gate_passed") is True
            and repeat_result.get("wp1112_panorama_gate_passed") is True
            and run_result.get("fatal_lines") == repeat_result.get("fatal_lines") == 0
            and run_result.get("cell_enomem_lines") == repeat_result.get("cell_enomem_lines") == 0
            and run_result.get("wp1055_std_bad_alloc_count") == repeat_result.get("wp1055_std_bad_alloc_count") == 0
        ),
        "land_hypothesis_rejected_by_repeated_blank": (
            (run["width"], run["height"]) == (1280, 720)
            and (repeat["width"], repeat["height"]) == (1280, 720)
            and tuple(run["pixels"][:3]) == tuple(repeat["pixels"][:3]) == BLUE
            and run["colors"][BLANK] == 5678
            and repeat["colors"][BLANK] == 5819
            and run["blank_component"]["largest_pixels"] == 5670
            and repeat["blank_component"]["largest_pixels"] == 5809
        ),
        "session_completion_separate": (
            run_result.get("session_finished") is False
            and repeat_result.get("session_finished") is False
            and run_result.get("peaceful_shutdown_observed") is False
            and repeat_result.get("peaceful_shutdown_observed") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1112",
        "passed": all(checks.values()),
        "classification": "bounded_terrain_ring_is_safe_but_residual_blank_is_not_missing_land",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "accepted_run": {
            "evidence": str(evidence.relative_to(ROOT)).replace("\\", "/"),
            "panorama_sha256": sha256_file(run["panorama"]),
            "terrain_base_submitted": run_result.get("wp1093_terrain_base_submitted"),
            "terrain_unique_draws": run_result.get("wp1096_terrain_lighted_draw_count"),
            "world_draws": run_result.get("native_world_present_world_draws"),
            "geometry_uploads": run_result.get("native_world_present_geometry_uploads"),
            "simulation_fps_average": run_result.get("wp1055_sim_fps_average"),
            "sky_blue_pixels": run["colors"][BLUE],
            "blank_pixels": run["colors"][BLANK],
            "black_pixels": run["colors"][BLACK],
            "blank_component": run["blank_component"],
        },
        "repeat_run": {
            "evidence": str(repeat_path.relative_to(ROOT)).replace("\\", "/"),
            "panorama_sha256": sha256_file(repeat["panorama"]),
            "terrain_base_submitted": repeat_result.get("wp1093_terrain_base_submitted"),
            "terrain_unique_draws": repeat_result.get("wp1096_terrain_lighted_draw_count"),
            "world_draws": repeat_result.get("native_world_present_world_draws"),
            "geometry_uploads": repeat_result.get("native_world_present_geometry_uploads"),
            "simulation_fps_average": repeat_result.get("wp1055_sim_fps_average"),
            "sky_blue_pixels": repeat["colors"][BLUE],
            "blank_pixels": repeat["colors"][BLANK],
            "black_pixels": repeat["colors"][BLACK],
            "blank_component": repeat["blank_component"],
        },
        "active_cells": sorted([list(cell) for cell in EXPECTED_CELLS]),
        "neighbor_initial_references": 0,
        "bounded_terrain_ring_accepted_on_rpcs3": True,
        "missing_adjacent_land_hypothesis_accepted": False,
        "session_completion_accepted": False,
        "broad_world_complete": False,
        "foliage_established": False,
        "physical_ps3_evidence": False,
        "next_candidate": "native_simple_water_surface_routing",
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1112_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"terrain={run_result.get('wp1093_terrain_base_submitted')}/"
        f"{run_result.get('wp1096_terrain_lighted_draw_count')} "
        f"blank={run['colors'][BLANK]}/{repeat['colors'][BLANK]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
