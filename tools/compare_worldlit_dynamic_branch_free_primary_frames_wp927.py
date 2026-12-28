#!/usr/bin/env python3
"""Compare expected magenta, dynamic-loop black, and WP-927 WorldLit frames."""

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
    expected_magenta_path: Path,
    dynamic_loop_path: Path,
    branch_free_path: Path,
) -> dict[str, object]:
    width, height, expected = read_ppm(expected_magenta_path)
    dynamic_width, dynamic_height, dynamic = read_ppm(dynamic_loop_path)
    probe_width, probe_height, probe = read_ppm(branch_free_path)
    dimensions_match = (
        (width, height) == (dynamic_width, dynamic_height)
        and (width, height) == (probe_width, probe_height)
    )
    left = int(width * 0.35)
    right = width - left
    top = int(height * 0.35)
    bottom = height - top
    target = {
        y * width + x
        for y in range(top, bottom)
        for x in range(left, right)
    }
    if dimensions_match:
        expected_difference = {
            index
            for index in range(width * height)
            if expected[index * 3 : index * 3 + 3]
            != probe[index * 3 : index * 3 + 3]
        }
        dynamic_difference = {
            index
            for index in range(width * height)
            if dynamic[index * 3 : index * 3 + 3]
            != probe[index * 3 : index * 3 + 3]
        }
    else:
        expected_difference = set()
        dynamic_difference = set()
    dynamic_target_difference = dynamic_difference & target
    dynamic_outside_difference = dynamic_difference - target
    probe_target_magenta = 0
    dynamic_target_black = 0
    for index in target:
        offset = index * 3
        after = probe[offset : offset + 3]
        before = dynamic[offset : offset + 3]
        probe_target_magenta += (
            after[0] >= 192 and after[1] <= 64 and after[2] >= 192
        )
        dynamic_target_black += max(before) <= 16
    reproduced = dimensions_match and not expected_difference
    replaced_black = (
        dimensions_match
        and bool(dynamic_target_difference)
        and not dynamic_outside_difference
        and probe_target_magenta > 0
        and dynamic_target_black > 0
    )
    passed = reproduced and replaced_black
    classification = (
        "branch_free_primary_reproduces_expected_magenta_and_replaces_dynamic_black"
        if passed
        else "branch_free_primary_differs_from_expected_magenta"
        if dimensions_match and expected_difference
        else "branch_free_primary_has_outside_target_change"
        if dynamic_outside_difference
        else "branch_free_primary_does_not_replace_dynamic_black"
        if dimensions_match
        else "inconclusive"
    )
    return {
        "schema_version": 1,
        "work_package": "WP-927",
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
        "expected_magenta_vs_branch_free_differing_pixels": len(
            expected_difference
        ),
        "dynamic_loop_vs_branch_free_differing_pixels": len(dynamic_difference),
        "dynamic_loop_vs_branch_free_target_differing_pixels": len(
            dynamic_target_difference
        ),
        "dynamic_loop_vs_branch_free_outside_differing_pixels": len(
            dynamic_outside_difference
        ),
        "branch_free_target_magenta_pixels": probe_target_magenta,
        "dynamic_loop_target_black_pixels": dynamic_target_black,
        "branch_free_reproduces_expected_magenta": reproduced,
        "branch_free_replaces_dynamic_black": replaced_black,
        "expected_magenta_present_sha256": sha256(expected_magenta_path),
        "dynamic_loop_present_sha256": sha256(dynamic_loop_path),
        "branch_free_present_sha256": sha256(branch_free_path),
        "ordinary_single_player_owner_world_visible": False,
        "physical_ps3_evidence": False,
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-magenta", type=Path, required=True)
    parser.add_argument("--dynamic-loop", type=Path, required=True)
    parser.add_argument("--branch-free", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.expected_magenta, args.dynamic_loop, args.branch_free)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
