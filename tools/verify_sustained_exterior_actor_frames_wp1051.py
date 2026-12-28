#!/usr/bin/env python3
"""Verify endpoint TES3MP exterior-actor A/B pairs across six updates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from verify_clean_exterior_actor_frames_wp1050 import verify
except ModuleNotFoundError:
    from tools.verify_clean_exterior_actor_frames_wp1050 import verify


CAPTURE_EPOCHS = (1, 6)
EXPECTED_EPOCHS = len(CAPTURE_EPOCHS)


def accept_endpoint(result: dict[str, object]) -> dict[str, object]:
    """Accept a coherent actor component despite sparse readback tearing."""

    base_passed = bool(result.get("passed"))
    component = result.get("largest_substantial_component", {})
    if not isinstance(component, dict):
        component = {}
    box = component.get("bounding_box", {})
    if not isinstance(box, dict):
        box = {}
    width = int(result.get("width", 0))
    height = int(result.get("height", 0))
    total_pixels = int(result.get("total_pixels", 0))
    substantial_pixels = int(result.get("substantial_differing_pixels", 0))
    component_pixels = int(component.get("pixels", 0))
    component_fraction = float(component.get("fraction_of_substantial", 0.0))
    energy_fraction = float(
        result.get("substantial_rgb_absolute_delta_fraction", 0.0)
    )
    box_x = int(box.get("x", 0))
    box_y = int(box.get("y", 0))
    box_width = int(box.get("width", 0))
    box_height = int(box.get("height", 0))
    actor_sized_component = bool(
        width > 0
        and height > 0
        and box_width > 0
        and box_height > 0
        and box_width <= width // 3
        and box_height <= height * 3 // 4
        and box_x > 0
        and box_x + box_width < width
        and box_y < height * 3 // 4
    )
    sparse_tearing_acceptance = bool(
        component_pixels >= 1_000
        and component_fraction >= 0.75
        and actor_sized_component
        and energy_fraction >= 0.75
        and 1_000 <= substantial_pixels <= total_pixels // 8
    )
    accepted = base_passed or sparse_tearing_acceptance
    result["wp1050_base_verifier_passed"] = base_passed
    result["wp1051_coherent_component_passed"] = sparse_tearing_acceptance
    result["wp1051_actor_sized_component"] = actor_sized_component
    result["wp1051_acceptance_path"] = (
        "wp1050_base_verifier"
        if base_passed
        else "coherent_actor_component_despite_sparse_readback_tearing"
        if sparse_tearing_acceptance
        else "inconclusive"
    )
    result["classification"] = (
        result.get("classification", "ordinary_exterior_actor_visible")
        if base_passed
        else "ordinary_exterior_actor_visible_with_sparse_readback_tearing"
        if sparse_tearing_acceptance
        else "inconclusive"
    )
    result["passed"] = accepted
    return result


def verify_evidence(evidence_directory: Path) -> dict[str, object]:
    epochs: list[dict[str, object]] = []
    for epoch in CAPTURE_EPOCHS:
        present = evidence_directory / (
            f"guest-sustained-actor-epoch-{epoch}-present.ppm"
        )
        absent = evidence_directory / (
            f"guest-sustained-actor-epoch-{epoch}-absent.ppm"
        )
        if not present.is_file() or not absent.is_file():
            epochs.append(
                {
                    "epoch": epoch,
                    "passed": False,
                    "missing_present": not present.is_file(),
                    "missing_absent": not absent.is_file(),
                }
            )
            continue
        result = accept_endpoint(verify(present, absent))
        result["work_package"] = "WP-1051"
        result["epoch"] = epoch
        epochs.append(result)

    present_hashes = {
        str(epoch.get("present_sha256", ""))
        for epoch in epochs
        if epoch.get("present_sha256")
    }
    absent_hashes = {
        str(epoch.get("absent_sha256", ""))
        for epoch in epochs
        if epoch.get("absent_sha256")
    }
    all_pairs_passed = len(epochs) == EXPECTED_EPOCHS and all(
        bool(epoch.get("passed")) for epoch in epochs
    )
    result = {
        "schema_version": 1,
        "work_package": "WP-1051",
        "purpose": (
            "isolate ordinary exterior TES3MP actor pixels at the first and "
            "sixth applied movement and dynamic-stat update epochs"
        ),
        "capture_epochs": list(CAPTURE_EPOCHS),
        "expected_epochs": EXPECTED_EPOCHS,
        "verified_epochs": sum(
            1 for epoch in epochs if bool(epoch.get("passed"))
        ),
        "all_pairs_passed": all_pairs_passed,
        "distinct_present_frames": len(present_hashes),
        "distinct_absent_frames": len(absent_hashes),
        "frame_sequence_changed": (
            len(present_hashes) >= 2 and len(absent_hashes) >= 2
        ),
        "epochs": epochs,
    }
    result["passed"] = bool(
        result["all_pairs_passed"] and result["frame_sequence_changed"]
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify_evidence(args.evidence_directory)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
