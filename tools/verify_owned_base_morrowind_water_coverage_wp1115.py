#!/usr/bin/env python3
"""Verify the same-EBOOT WP1115 simple-water coverage classification."""

from __future__ import annotations

import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTROL = ROOT / "reports/runtime/wp1115-base-morrowind-water-coverage-control-rpcs3-0003"
DEFAULT_PROBE = ROOT / "reports/runtime/wp1115-base-morrowind-water-coverage-probe-rpcs3-0001"
DEFAULT_CONTROL_STAGE = ROOT / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-control-rpcs3-v1"
DEFAULT_PROBE_STAGE = ROOT / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-probe-rpcs3-v1"
EBOOT_SHA256 = "6cc630fa7feb698907b618e5d9afbc146a76d23a387f47bfc87a8262fa51a088"
PALE = (245, 235, 224)
MAGENTA = (255, 0, 255)
MARKER = re.compile(
    r"^OPENMW_PS3_WP1115_WATER_COVERAGE schema=1 diagnostic=1 "
    r"fragment=constant_magenta source_blend=alpha depth_test=1 depth_write=0 "
    r"geometry=\d+ indices=9600$",
    re.MULTILINE,
)
WATER_ROUTE = (
    "OPENMW_PS3_WP1113_SIMPLE_WATER_ROUTE schema=1 release_default=1 "
    "state=OpenMWPS3WaterEnvironment render_bin=OpenMWPS3WorldBin bin=0 "
    "override=1 blend=alpha depth_write=0"
)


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
    pixels = parts[3]
    if len(pixels) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, pixels


def color_indices(pixels: bytes, color: tuple[int, int, int]) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(pixels), 3)
        if tuple(pixels[offset : offset + 3]) == color
    }


def largest_component(
    indices: set[int], width: int, height: int
) -> dict[str, int] | None:
    remaining = set(indices)
    largest: list[int] = []
    while remaining:
        seed = remaining.pop()
        component = [seed]
        queue = deque([seed])
        while queue:
            index = queue.popleft()
            x, y = index % width, index // width
            for candidate in (
                index - 1 if x else -1,
                index + 1 if x + 1 < width else -1,
                index - width if y else -1,
                index + width if y + 1 < height else -1,
            ):
                if candidate in remaining:
                    remaining.remove(candidate)
                    component.append(candidate)
                    queue.append(candidate)
        if len(component) > len(largest):
            largest = component
    if not largest:
        return None
    xs = [index % width for index in largest]
    ys = [index // width for index in largest]
    return {
        "pixels": len(largest),
        "left": min(xs),
        "top": min(ys),
        "right": max(xs),
        "bottom": max(ys),
        "width": max(xs) - min(xs) + 1,
        "height": max(ys) - min(ys) + 1,
    }


def load_run(path: Path) -> dict[str, object]:
    result_path = path / "result.json"
    tty_path = path / "TTY.log"
    panorama = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    width, height, pixels = read_ppm(panorama)
    colors = Counter(zip(pixels[0::3], pixels[1::3], pixels[2::3]))
    pale_indices = color_indices(pixels, PALE)
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "width": width,
        "height": height,
        "colors": colors,
        "pale_component": largest_component(pale_indices, width, height),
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
        "water_coverage_mode": result.get("wp1115_water_coverage_mode"),
        "water_coverage_records": result.get("wp1115_water_coverage_record_count"),
        "pale_pixels": run["colors"][PALE],
        "exact_magenta_pixels": run["colors"][MAGENTA],
        "largest_pale_component": run["pale_component"],
        "maximum_exterior_residents": result.get("wp1114_maximum_exterior_residents"),
        "simulation_fps_average": result.get("wp1055_sim_fps_average"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, default=DEFAULT_CONTROL)
    parser.add_argument("--probe", type=Path, default=DEFAULT_PROBE)
    parser.add_argument("--control-stage", type=Path, default=DEFAULT_CONTROL_STAGE)
    parser.add_argument("--probe-stage", type=Path, default=DEFAULT_PROBE_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    control_path = args.control.resolve(strict=True)
    probe_path = args.probe.resolve(strict=True)
    control_stage_path = args.control_stage.resolve(strict=True)
    probe_stage_path = args.probe_stage.resolve(strict=True)
    output = args.output or probe_path / "water-coverage-verification.json"
    control = load_run(control_path)
    probe = load_run(probe_path)
    control_stage = json.loads(
        (control_stage_path / "result.json").read_text(encoding="utf-8")
    )
    probe_stage = json.loads(
        (probe_stage_path / "result.json").read_text(encoding="utf-8")
    )
    control_result = control["result"]
    probe_result = probe["result"]
    control_component = control["pale_component"]
    probe_component = probe["pale_component"]

    checks = {
        "same_eboot_stage_pair": (
            control_stage.get("work_package") == "WP-1115"
            and probe_stage.get("work_package") == "WP-1115"
            and control_stage.get("water_coverage_mode") == "control"
            and probe_stage.get("water_coverage_mode") == "probe"
            and control_stage.get("water_coverage_probe_enabled") is False
            and probe_stage.get("water_coverage_probe_enabled") is True
            and control_stage.get("wp1115_eboot_sha256") == EBOOT_SHA256
            and probe_stage.get("wp1115_eboot_sha256") == EBOOT_SHA256
            and control_stage.get("same_eboot_pair") is True
            and probe_stage.get("same_eboot_pair") is True
        ),
        "diagnostic_only_contract": (
            control_stage.get("diagnostic_only") is True
            and probe_stage.get("diagnostic_only") is True
            and control_stage.get("production_behavior_changed") is False
            and probe_stage.get("production_behavior_changed") is False
            and control_stage.get("bounded_simple_water_preserved") is True
            and probe_stage.get("bounded_simple_water_preserved") is True
            and control_stage.get("stationary_local_settling_preserved") is True
            and probe_stage.get("stationary_local_settling_preserved") is True
        ),
        "exact_marker_pair": (
            len(MARKER.findall(control["tty"])) == 0
            and len(MARKER.findall(probe["tty"])) == 1
            and control["tty"].count(WATER_ROUTE) == 1
            and probe["tty"].count(WATER_ROUTE) == 1
        ),
        "accepted_runner_pair": (
            control_result.get("wp1061_gate_passed") is True
            and probe_result.get("wp1061_gate_passed") is True
            and control_result.get("wp1115_water_coverage_gate_passed") is True
            and probe_result.get("wp1115_water_coverage_gate_passed") is True
            and control_result.get("wp1115_water_coverage_record_count") == 0
            and probe_result.get("wp1115_water_coverage_record_count") == 1
        ),
        "inherited_world_routes": (
            control_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and probe_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and control_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and probe_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and control_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and probe_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and control_result.get("wp1114_maximum_exterior_residents") == 128
            and probe_result.get("wp1114_maximum_exterior_residents") == 128
        ),
        "healthy_pair": healthy(control) and healthy(probe),
        "panorama_pair": (
            (control["width"], control["height"]) == (1280, 720)
            and (probe["width"], probe["height"]) == (1280, 720)
            and control_result.get("wp1115_panorama_image_observed") is True
            and probe_result.get("wp1115_panorama_image_observed") is True
        ),
        "no_visible_magenta_water": (
            control["colors"][MAGENTA] == 0 and probe["colors"][MAGENTA] == 0
        ),
        "pale_gap_persists": (
            control_component is not None
            and probe_component is not None
            and control_component["pixels"] > 5000
            and probe_component["pixels"] > 5000
            and abs(control_component["top"] - probe_component["top"]) <= 1
            and abs(control_component["height"] - probe_component["height"]) <= 1
            and abs(control_component["width"] - probe_component["width"]) <= 1
            and abs(control_component["left"] - probe_component["left"]) <= 20
        ),
        "claims_remain_open": (
            control_result.get("wp1115_correct_water_coverage_claimed") is False
            and probe_result.get("wp1115_correct_water_coverage_claimed") is False
            and control_result.get("wp1115_physical_ps3_claimed") is False
            and probe_result.get("wp1115_physical_ps3_claimed") is False
            and control_result.get("wp1114_broad_world_complete") is False
            and probe_result.get("wp1114_broad_world_complete") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1115",
        "passed": all(checks.values()),
        "classification": "pale_horizon_gap_is_not_visible_simple_water_coverage",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "control": summarize(control),
        "probe": summarize(probe),
        "visible_constant_magenta_water_coverage": False,
        "pale_gap_persists_with_water_probe": True,
        "water_candidate_rejected_for_pale_gap": True,
        "broad_world_complete": False,
        "single_player_session_complete": False,
        "physical_ps3_evidence": False,
        "next_candidate": "classify_uncovered_pale_horizon_against_terrain_land_grid_and_clear_fog",
    }
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        f"WP1115_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"pale={control['colors'][PALE]}/{probe['colors'][PALE]} "
        f"magenta={control['colors'][MAGENTA]}/{probe['colors'][MAGENTA]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
