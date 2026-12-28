#!/usr/bin/env python3
"""Compare WP-928 magenta with WP-932 CPU-patched ambient-floor white."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
    from verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
    )
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm
    from tools.verify_single_player_world_diagnostic_triangle_frames_wp907 import (
        _inside_triangle,
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(magenta_path: Path, cpu_patched_path: Path) -> dict[str, object]:
    width, height, magenta = read_ppm(magenta_path)
    after_width, after_height, cpu_patched = read_ppm(cpu_patched_path)
    dimensions_match = (width, height) == (after_width, after_height)
    points = (
        ((-0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.25 + 1.0) * width * 0.5, (1.0 - -0.22) * height * 0.5),
        ((0.0 + 1.0) * width * 0.5, (1.0 - 0.28) * height * 0.5),
    )
    triangle = {
        y * width + x
        for y in range(height)
        for x in range(width)
        if _inside_triangle(x + 0.5, y + 0.5, *points)
    }
    difference = (
        {
            index
            for index in range(width * height)
            if magenta[index * 3 : index * 3 + 3]
            != cpu_patched[index * 3 : index * 3 + 3]
        }
        if dimensions_match
        else set()
    )
    reference_magenta = 0
    cpu_patched_white = 0
    for index in triangle:
        offset = index * 3
        before = magenta[offset : offset + 3]
        after = cpu_patched[offset : offset + 3]
        reference_magenta += (
            before[0] >= 192 and before[1] <= 64 and before[2] >= 192
        )
        cpu_patched_white += min(after) >= 192
    exact_change = dimensions_match and difference == triangle
    colors_pass = (
        bool(triangle)
        and reference_magenta * 100 >= len(triangle) * 95
        and cpu_patched_white * 100 >= len(triangle) * 95
    )
    passed = exact_change and colors_pass
    classification = (
        "cpu_patched_ambient_floor_white_replaces_magenta_at_exact_triangle"
        if passed
        else "cpu_patched_ambient_floor_change_escaped_triangle"
        if dimensions_match and difference - triangle
        else "cpu_patched_ambient_floor_did_not_replace_exact_triangle"
        if dimensions_match
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-932",
        "classification": classification,
        "dimensions_match": dimensions_match,
        "width": width,
        "height": height,
        "known_triangle_pixels": len(triangle),
        "differing_pixels": len(difference),
        "outside_triangle_differing_pixels": len(difference - triangle),
        "missing_triangle_differing_pixels": len(triangle - difference),
        "reference_triangle_magenta_pixels": reference_magenta,
        "cpu_patched_triangle_white_pixels": cpu_patched_white,
        "cpu_patched_change_exactly_bounded_to_triangle": exact_change,
        "magenta_reference_sha256": _sha256(magenta_path),
        "cpu_patched_sha256": _sha256(cpu_patched_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--magenta-reference", type=Path, required=True)
    parser.add_argument("--cpu-patched", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.magenta_reference, args.cpu_patched)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
