#!/usr/bin/env python3
"""Compare WP923, WP924, and WP910 frames around ambient plus emission."""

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
    material_ambient_path: Path,
    ambient_emission_path: Path,
    production_lighting_path: Path,
) -> dict[str, object]:
    width, height, baseline = read_ppm(material_ambient_path)
    probe_width, probe_height, probe = read_ppm(ambient_emission_path)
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
    baseline_target_magenta = 0
    probe_target_magenta = 0
    for y in range(top, bottom):
        for x in range(left, right):
            offset = (y * width + x) * 3
            before = baseline[offset : offset + 3]
            after = probe[offset : offset + 3]
            baseline_target_magenta += (
                before[0] >= 192 and before[1] <= 64 and before[2] >= 192
            )
            probe_target_magenta += (
                after[0] >= 192 and after[1] <= 64 and after[2] >= 192
            )
    matches_known_magenta = (
        dimensions_match
        and not probe_difference
        and baseline_target_magenta > 0
        and probe_target_magenta == baseline_target_magenta
    )
    matches_production_lighting = (
        dimensions_match and bool(probe_difference) and not lighting_difference
    )
    outside_only = (
        dimensions_match and bool(probe_difference) and not target_difference
    )
    classification = (
        "ambient_emission_addition_reproduces_known_magenta"
        if matches_known_magenta
        else "ambient_emission_addition_reproduces_production_lighting_frame"
        if matches_production_lighting
        else "ambient_emission_addition_has_outside_target_effect"
        if outside_only
        else "ambient_emission_addition_changes_target"
        if dimensions_match and bool(target_difference)
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-924",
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
        "material_ambient_vs_ambient_emission_differing_pixels": len(
            probe_difference
        ),
        "material_ambient_vs_ambient_emission_target_differing_pixels": len(
            target_difference
        ),
        "ambient_emission_vs_production_lighting_differing_pixels": len(
            lighting_difference
        ),
        "material_ambient_target_magenta_pixels": baseline_target_magenta,
        "ambient_emission_target_magenta_pixels": probe_target_magenta,
        "ambient_emission_addition_reproduces_known_magenta": matches_known_magenta,
        "ambient_emission_addition_reproduces_production_lighting_frame": (
            matches_production_lighting
        ),
        "ambient_emission_addition_has_outside_target_effect": outside_only,
        "material_ambient_present_sha256": sha256(material_ambient_path),
        "ambient_emission_present_sha256": sha256(ambient_emission_path),
        "production_lighting_present_sha256": sha256(production_lighting_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": dimensions_match and classification != "inconclusive",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--material-ambient", type=Path, required=True)
    parser.add_argument("--ambient-emission", type=Path, required=True)
    parser.add_argument("--production-lighting", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(
        args.material_ambient,
        args.ambient_emission,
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
