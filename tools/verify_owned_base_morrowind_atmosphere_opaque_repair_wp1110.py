#!/usr/bin/env python3
"""Verify the rejected WP1110 early opaque atmosphere repair."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1110-base-morrowind-atmosphere-opaque-repair-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1110-owned-base-morrowind-atmosphere-opaque-repair-rpcs3-v1"
EBOOT_SHA256 = "af82b04af50eaf639a8498e40a80299e3af0e632709924c6b49e20ac56f4645c"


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "atmosphere-opaque-repair-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    result = json.loads((evidence / "result.json").read_text(encoding="utf-8-sig"))
    tty = (evidence / "TTY.log").read_text(encoding="utf-8", errors="replace")
    marker_pattern = re.compile(
        r"^OPENMW_PS3_WP1110_ATMOSPHERE_OPAQUE_REPAIR schema=1 "
        r"release_default=1 sky_pass=0 source_cull=2 applied_cull=0 "
        r"source_blend=1 applied_blend=0 cloud_pass_affected=0$",
        re.MULTILINE,
    )
    marker_count = len(marker_pattern.findall(tty))
    panorama_path = evidence / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    width, height, pixels = read_ppm(panorama_path)
    colors = Counter(map(tuple, zip(pixels[0::3], pixels[1::3], pixels[2::3])))
    black = (0, 0, 0)
    sky_blue = (117, 160, 215)
    prior_blank = (245, 235, 224)
    total_pixels = width * height
    black_pixels = colors[black]
    nonblack_pixels = total_pixels - black_pixels
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1110"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1110_eboot_sha256") == EBOOT_SHA256
            and stage.get("atmosphere_opaque_repair_release_default") is True
            and stage.get("atmosphere_pass0_source_cull_mode") == "back"
            and stage.get("atmosphere_pass0_applied_cull_mode") == "none"
            and stage.get("atmosphere_pass0_source_blend_mode") == "alpha"
            and stage.get("atmosphere_pass0_applied_blend_mode") == "disabled"
            and stage.get("cloud_pass2_cull_mode_preserved") is True
            and stage.get("cloud_pass2_blend_mode_preserved") is True
            and stage.get("non_sky_cull_mode_preserved") is True
            and stage.get("non_sky_blend_mode_preserved") is True
        ),
        "runner_contract": (
            result.get("passed") is True
            and result.get("timed_out") is False
            and result.get("wp1061_gate_passed") is True
            and result.get("wp1110_atmosphere_opaque_repair_gate_passed") is True
            and result.get("wp1110_atmosphere_panorama_gate_passed") is True
            and result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
        ),
        "runtime_repair_marker": marker_count == 1,
        "near_black_panorama_regression": (
            (width, height) == (1280, 720)
            and tuple(pixels[:3]) == black
            and black_pixels == 921496
            and nonblack_pixels == 104
            and colors[sky_blue] == 0
            and colors[prior_blank] == 0
        ),
        "world_route_remained_active": (
            result.get("native_world_present_world_draws") == 469
            and result.get("native_world_present_geometry_uploads") == 226
            and result.get("native_world_presented") is True
            and result.get("wp1059_returned_to_world_after_race") is True
            and result.get("wp1055_sim_fps_average", 0) > 30
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1110",
        "passed": all(checks.values()),
        "classification": "early_two_sided_opaque_pass0_yields_near_black_panorama",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "runtime_repair_marker_count": marker_count,
        "panorama": {
            "width": width,
            "height": height,
            "sha256": sha256_file(panorama_path),
            "top_left_rgb": list(pixels[:3]),
            "black_pixels": black_pixels,
            "nonblack_pixels": nonblack_pixels,
            "wp1108_sky_blue_pixels": colors[sky_blue],
            "wp1109_blank_background_pixels": colors[prior_blank],
        },
        "route": {
            "world_draws": result.get("native_world_present_world_draws"),
            "geometry_uploads": result.get("native_world_present_geometry_uploads"),
            "simulation_fps_average": result.get("wp1055_sim_fps_average"),
        },
        "early_opaque_repair_accepted": False,
        "next_candidate": "late_shader_and_raster_reassert_after_texture_binding",
        "physical_ps3_evidence": False,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1110_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"black={black_pixels} nonblack={nonblack_pixels}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
