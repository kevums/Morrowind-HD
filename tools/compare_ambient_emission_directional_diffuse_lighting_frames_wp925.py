#!/usr/bin/env python3
"""Compare WP924, WP925, and WP910 frames around directional diffuse."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(
    ambient_emission_path: Path,
    directional_diffuse_path: Path,
    production_lighting_path: Path,
) -> dict[str, object]:
    width, height, baseline = read_ppm(ambient_emission_path)
    probe_width, probe_height, probe = read_ppm(directional_diffuse_path)
    lighting_width, lighting_height, lighting = read_ppm(production_lighting_path)
    dimensions_match = (
        (width, height) == (probe_width, probe_height)
        and (width, height) == (lighting_width, lighting_height)
    )
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    if dimensions_match:
        probe_difference = {
            index
            for index in range(width * height)
            if baseline[index * 3 : index * 3 + 3]
            != probe[index * 3 : index * 3 + 3]
        }
        lighting_difference = {
            index
            for index in range(width * height)
            if probe[index * 3 : index * 3 + 3]
            != lighting[index * 3 : index * 3 + 3]
        }
    else:
        probe_difference = set()
        lighting_difference = set()
    target_difference = {
        index
        for index in probe_difference
        if left <= index % width < right and top <= index // width < bottom
    }
    outside_difference = probe_difference - target_difference
    baseline_target_magenta = 0
    probe_target_white = 0
    magenta_to_white = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = baseline[offset : offset + 3]
            after = probe[offset : offset + 3]
            before_magenta = (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            after_white = min(after) >= 192
            baseline_target_magenta += before_magenta
            probe_target_white += after_white
            magenta_to_white += before_magenta and after_white
    reaches_expected_white = (
        dimensions_match
        and baseline_target_magenta > 0
        and magenta_to_white * 100 >= baseline_target_magenta * 95
        and not outside_difference
    )
    matches_production_lighting = (
        dimensions_match and bool(probe_difference) and not lighting_difference
    )
    outside_only = (
        dimensions_match and bool(probe_difference) and not target_difference
    )
    classification = (
        "directional_diffuse_reaches_expected_white"
        if reaches_expected_white
        else "directional_diffuse_reproduces_production_lighting_frame"
        if matches_production_lighting
        else "directional_diffuse_has_outside_target_effect"
        if outside_difference or outside_only
        else "directional_diffuse_changes_target_unexpectedly"
        if dimensions_match and bool(target_difference)
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-925",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "diagnostic_target_box": {
            "x": left,
            "y": top,
            "width": right - left,
            "height": bottom - top,
        },
        "ambient_emission_vs_directional_diffuse_differing_pixels": len(
            probe_difference
        ),
        "ambient_emission_vs_directional_diffuse_target_differing_pixels": len(
            target_difference
        ),
        "ambient_emission_vs_directional_diffuse_outside_differing_pixels": len(
            outside_difference
        ),
        "directional_diffuse_vs_production_lighting_differing_pixels": len(
            lighting_difference
        ),
        "ambient_emission_target_magenta_pixels": baseline_target_magenta,
        "directional_diffuse_target_white_pixels": probe_target_white,
        "ambient_emission_magenta_to_directional_diffuse_white_pixels": (
            magenta_to_white
        ),
        "directional_diffuse_reaches_expected_white": reaches_expected_white,
        "directional_diffuse_reproduces_production_lighting_frame": (
            matches_production_lighting
        ),
        "directional_diffuse_has_outside_target_effect": bool(outside_difference),
        "ambient_emission_present_sha256": sha256(ambient_emission_path),
        "directional_diffuse_present_sha256": sha256(directional_diffuse_path),
        "production_lighting_present_sha256": sha256(production_lighting_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": dimensions_match and classification != "inconclusive",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ambient-emission", type=Path, required=True)
    parser.add_argument("--directional-diffuse", type=Path, required=True)
    parser.add_argument("--production-lighting", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(
        args.ambient_emission,
        args.directional_diffuse,
        args.production_lighting,
    )
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
