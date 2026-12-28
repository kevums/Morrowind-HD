#!/usr/bin/env python3
"""Verify a clean ordinary exterior-actor A/B despite low-level scene drift."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path

try:
    from verify_remote_actor_ab_frames_wp898 import read_ppm
except ModuleNotFoundError:
    from tools.verify_remote_actor_ab_frames_wp898 import read_ppm


SUBSTANTIAL_RGB_DELTA = 48


def bounding_box(
    width: int, indices: list[int]
) -> dict[str, int]:
    if not indices:
        return {"x": 0, "y": 0, "width": 0, "height": 0}
    minimum_x = width
    minimum_y = max(indices) // width + 1
    maximum_x = -1
    maximum_y = -1
    for index in indices:
        x = index % width
        y = index // width
        minimum_x = min(minimum_x, x)
        minimum_y = min(minimum_y, y)
        maximum_x = max(maximum_x, x)
        maximum_y = max(maximum_y, y)
    return {
        "x": minimum_x,
        "y": minimum_y,
        "width": maximum_x - minimum_x + 1,
        "height": maximum_y - minimum_y + 1,
    }


def largest_component(
    width: int, height: int, indices: list[int]
) -> dict[str, object]:
    mask = bytearray(width * height)
    for index in indices:
        mask[index] = 1
    largest: list[int] = []
    for seed in indices:
        if not mask[seed]:
            continue
        component: list[int] = []
        pending: deque[int] = deque([seed])
        mask[seed] = 0
        while pending:
            index = pending.pop()
            component.append(index)
            x = index % width
            y = index // width
            for neighbor_x, neighbor_y in (
                (x - 1, y - 1),
                (x, y - 1),
                (x + 1, y - 1),
                (x - 1, y),
                (x + 1, y),
                (x - 1, y + 1),
                (x, y + 1),
                (x + 1, y + 1),
            ):
                if not (0 <= neighbor_x < width and 0 <= neighbor_y < height):
                    continue
                neighbor = neighbor_y * width + neighbor_x
                if mask[neighbor]:
                    mask[neighbor] = 0
                    pending.append(neighbor)
        if len(component) > len(largest):
            largest = component
    return {
        "pixels": len(largest),
        "fraction_of_substantial": (
            len(largest) / len(indices) if indices else 0.0
        ),
        "bounding_box": bounding_box(width, largest),
    }


def verify(present_path: Path, absent_path: Path) -> dict[str, object]:
    width, height, present = read_ppm(present_path)
    absent_width, absent_height, absent = read_ppm(absent_path)
    if (width, height) != (absent_width, absent_height):
        return {
            "schema_version": 1,
            "work_package": "WP-1050",
            "passed": False,
            "dimensions_match": False,
            "present_dimensions": [width, height],
            "absent_dimensions": [absent_width, absent_height],
        }

    raw_indices: list[int] = []
    substantial_indices: list[int] = []
    total_rgb_absolute_delta = 0
    substantial_rgb_absolute_delta = 0
    world_region_height = height * 3 // 4
    substantial_world_region_pixels = 0
    for index in range(width * height):
        offset = index * 3
        delta = sum(
            abs(present[offset + channel] - absent[offset + channel])
            for channel in range(3)
        )
        if not delta:
            continue
        raw_indices.append(index)
        total_rgb_absolute_delta += delta
        if delta < SUBSTANTIAL_RGB_DELTA:
            continue
        substantial_indices.append(index)
        substantial_rgb_absolute_delta += delta
        if index // width < world_region_height:
            substantial_world_region_pixels += 1

    total_pixels = width * height
    raw_bbox = bounding_box(width, raw_indices)
    substantial_bbox = bounding_box(width, substantial_indices)
    component = largest_component(width, height, substantial_indices)
    component_bbox = component["bounding_box"]
    bounded_substantial_difference = (
        1_000 <= len(substantial_indices) <= total_pixels // 8
    )
    actor_sized_bbox = (
        substantial_bbox["width"] <= width // 3
        and substantial_bbox["height"] <= height * 3 // 4
        and substantial_bbox["x"] > 0
        and substantial_bbox["x"] + substantial_bbox["width"] < width
        and substantial_bbox["y"] < world_region_height
    )
    coherent_component = (
        component["pixels"] >= 1_000
        and component["fraction_of_substantial"] >= 0.5
        and component_bbox["width"] <= width // 3
        and component_bbox["height"] <= height * 3 // 4
    )
    substantial_delta_fraction = (
        substantial_rgb_absolute_delta / total_rgb_absolute_delta
        if total_rgb_absolute_delta
        else 0.0
    )
    actor_contribution_isolated = (
        bounded_substantial_difference
        and actor_sized_bbox
        and coherent_component
        and substantial_delta_fraction >= 0.75
    )
    background_drift_observed = raw_bbox != substantial_bbox
    passed = bool(raw_indices) and actor_contribution_isolated
    return {
        "schema_version": 1,
        "work_package": "WP-1050",
        "passed": passed,
        "classification": (
            "ordinary_exterior_actor_visible_with_low_level_background_drift"
            if passed and background_drift_observed
            else "ordinary_exterior_actor_visible"
            if passed
            else "inconclusive"
        ),
        "dimensions_match": True,
        "width": width,
        "height": height,
        "total_pixels": total_pixels,
        "raw_differing_pixels": len(raw_indices),
        "raw_rgb_absolute_delta": total_rgb_absolute_delta,
        "raw_bounding_box": raw_bbox,
        "substantial_rgb_delta_threshold": SUBSTANTIAL_RGB_DELTA,
        "substantial_differing_pixels": len(substantial_indices),
        "substantial_differing_fraction": (
            len(substantial_indices) / total_pixels
        ),
        "substantial_rgb_absolute_delta": substantial_rgb_absolute_delta,
        "substantial_rgb_absolute_delta_fraction": substantial_delta_fraction,
        "substantial_bounding_box": substantial_bbox,
        "substantial_world_region_pixels": substantial_world_region_pixels,
        "substantial_world_region_fraction": (
            substantial_world_region_pixels / len(substantial_indices)
            if substantial_indices
            else 0.0
        ),
        "largest_substantial_component": component,
        "bounded_substantial_difference": bounded_substantial_difference,
        "actor_sized_bounding_box": actor_sized_bbox,
        "coherent_actor_component": coherent_component,
        "background_drift_observed": background_drift_observed,
        "actor_contribution_isolated": actor_contribution_isolated,
        "present_sha256": hashlib.sha256(present_path.read_bytes()).hexdigest(),
        "absent_sha256": hashlib.sha256(absent_path.read_bytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--present", type=Path, required=True)
    parser.add_argument("--absent", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.present, args.absent)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
