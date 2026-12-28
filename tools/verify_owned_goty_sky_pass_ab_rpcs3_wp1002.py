#!/usr/bin/env python3
"""Verify WP1002 atmosphere and cloud pass framebuffer contributions."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import verify_owned_goty_sky_native_rpcs3_wp1000 as verify_wp1000
import verify_owned_goty_sky_pixel_ab_rpcs3_wp1001 as verify_wp1001


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "d35c8d7460284d0cc971a063f9996587e70140d4b7ddca5f4080d2a932b9a513"
EXPECTED_LINKED_ELF_SHA256 = "df44f3873fd1f89a1faff627a4b64cc51c36e0ef77f1714641f200696b004edf"
PAIR_RESULT = (
    ROOT / "artifacts/diagnostics/wp1002-owned-goty-sky-pass-ab-rpcs3-v1/result.json"
)
STAGE_ROOT = ROOT / "artifacts/diagnostics/wp1002-owned-goty-sky-pass-ab-rpcs3-v1"
SINK_SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
WIDTH = verify_wp1001.WIDTH
HEIGHT = verify_wp1001.HEIGHT
SKY_ROI = verify_wp1001.SKY_ROI
ENABLED_SKY_COLOR = verify_wp1001.ENABLED_SKY_COLOR
SUPPRESSED_SKY_COLOR = verify_wp1001.SUPPRESSED_SKY_COLOR
FILTER_PREFIX = "OPENMW_PS3_WP1002_SKY_PASS_FILTER "


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def valid_route(result: dict[str, object]) -> bool:
    return (
        result.get("passed") is True
        and result.get("wp961_gate_passed") is True
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 11
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
    )


def native_passes(evidence: Path) -> list[int]:
    trace = evidence / "sky-native-submission.txt"
    if not trace.is_file():
        return []
    records = verify_wp1000.records(
        trace.read_text(encoding="utf-8"), verify_wp1000.NATIVE_DRAW_PREFIX
    )
    if not all(
        verify_wp1000.integer(record, "submitted") == 1
        and verify_wp1000.integer(record, "program") == 8
        for record in records
    ):
        raise ValueError(f"Invalid WP1002 native sky trace: {trace}")
    return [verify_wp1000.integer(record, "sky_pass") for record in records]


def verify(full_dir: Path, atmosphere_dir: Path, no_sky_dir: Path) -> dict[str, object]:
    full_dir = full_dir.resolve(strict=True)
    atmosphere_dir = atmosphere_dir.resolve(strict=True)
    no_sky_dir = no_sky_dir.resolve(strict=True)
    variants = {
        "full-sky": full_dir,
        "atmosphere-only": atmosphere_dir,
        "no-sky": no_sky_dir,
    }
    required = [PAIR_RESULT, SINK_SOURCE]
    for variant, evidence in variants.items():
        required.extend(
            (
                STAGE_ROOT / variant / "result.json",
                evidence / "result.json",
                evidence / "TTY.log",
                evidence / "guest-door-transition-frame.ppm",
                evidence / "sky-leaf-contract.txt",
            )
        )
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    pair = json.loads(PAIR_RESULT.read_text(encoding="utf-8"))
    stages = {
        variant: json.loads(
            (STAGE_ROOT / variant / "result.json").read_text(encoding="utf-8")
        )
        for variant in variants
    }
    results = {
        variant: json.loads(
            (evidence / "result.json").read_text(encoding="utf-8")
        )
        for variant, evidence in variants.items()
    }
    frames = {
        variant: verify_wp1001.read_ppm(
            evidence / "guest-door-transition-frame.ppm"
        )
        for variant, evidence in variants.items()
    }
    passes = {
        variant: native_passes(evidence)
        for variant, evidence in variants.items()
    }
    filter_records = {
        variant: verify_wp1000.records(
            (evidence / "TTY.log").read_text(encoding="utf-8", errors="replace"),
            FILTER_PREFIX,
        )
        for variant, evidence in variants.items()
    }
    roi_colors = {
        variant: Counter(verify_wp1001.roi_pixels(frame, SKY_ROI))
        for variant, frame in frames.items()
    }

    full_pixels = list(verify_wp1001.pixels(frames["full-sky"]))
    atmosphere_pixels = list(
        verify_wp1001.pixels(frames["atmosphere-only"])
    )
    no_sky_pixels = list(verify_wp1001.pixels(frames["no-sky"]))
    atmosphere_background = [
        index
        for index, (atmosphere, no_sky) in enumerate(
            zip(atmosphere_pixels, no_sky_pixels)
        )
        if atmosphere == ENABLED_SKY_COLOR
        and no_sky == SUPPRESSED_SKY_COLOR
    ]
    cloud_background_changed = sum(
        full_pixels[index] != atmosphere_pixels[index]
        for index in atmosphere_background
    )
    cloud_changed_pixels = 0
    cloud_large_delta_pixels = 0
    cloud_absolute_channel_delta = 0
    for full, atmosphere in zip(full_pixels, atmosphere_pixels):
        delta = tuple(a - b for a, b in zip(full, atmosphere))
        magnitude = max(abs(value) for value in delta)
        if magnitude != 0:
            cloud_changed_pixels += 1
        if magnitude >= 2:
            cloud_large_delta_pixels += 1
        cloud_absolute_channel_delta += sum(abs(value) for value in delta)
    atmosphere_changed_pixels = sum(
        atmosphere != no_sky
        for atmosphere, no_sky in zip(atmosphere_pixels, no_sky_pixels)
    )
    yellow_pixels = {
        variant: sum(pixel == (255, 255, 0) for pixel in frame_pixels)
        for variant, frame_pixels in (
            (variant, list(verify_wp1001.pixels(frame)))
            for variant, frame in frames.items()
        )
    }

    checks: dict[str, bool] = {}
    checks["paired_stage_contract"] = (
        pair.get("work_package") == "WP-1002"
        and pair.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and pair.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and pair.get("normalized_common_payload_files") == 381
        and pair.get("owner_content_hashes_match") is True
        and pair.get("physical_hardware_target") is False
    )
    checks["variant_stage_contracts"] = all(
        stages[variant].get("ab_variant") == variant
        and stages[variant].get("expected_native_sky_passes") == expected
        and stages[variant].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        for variant, expected in (
            ("full-sky", [0, 2]),
            ("atmosphere-only", [0]),
            ("no-sky", []),
        )
    )
    checks["ordinary_routes_pass"] = all(valid_route(result) for result in results.values())
    checks["native_pass_partition"] = passes == {
        "full-sky": [0, 2],
        "atmosphere-only": [0],
        "no-sky": [],
    }
    checks["cloud_filter_is_single_variant"] = (
        filter_records["full-sky"] == []
        and len(filter_records["atmosphere-only"]) == 1
        and verify_wp1000.integer(
            filter_records["atmosphere-only"][0], "suppress_clouds"
        )
        == 1
        and filter_records["no-sky"] == []
    )
    checks["sky_roi_partition"] = (
        roi_colors["full-sky"] == Counter({ENABLED_SKY_COLOR: 30000})
        and roi_colors["atmosphere-only"]
        == Counter({ENABLED_SKY_COLOR: 30000})
        and roi_colors["no-sky"]
        == Counter({SUPPRESSED_SKY_COLOR: 30000})
    )
    checks["atmosphere_background_contribution"] = (
        len(atmosphere_background) == 477615
        and atmosphere_changed_pixels > 850000
    )
    checks["no_cloud_background_contribution_observed"] = (
        cloud_background_changed == 0
        and cloud_changed_pixels == 6906
        and cloud_large_delta_pixels == 1
    )
    checks["intermittent_slivers_did_not_recur"] = all(
        count == 0 for count in yellow_pixels.values()
    )
    source = SINK_SOURCE.read_text(encoding="utf-8")
    checks["static_release_disabled_filter_boundary"] = all(
        marker in source
        for marker in (
            "wp1002-suppress-clouds.enabled",
            "if (skyProgram && draw.skyPass == 2",
            "wp1002CloudPassSuppressed()",
            "skip(ResourceLowerStatus::UnsupportedProgram);",
        )
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1002",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "atmosphere_contributes_background_cloud_pass_has_no_observed_background_pixels",
        "evidence": {
            variant: str(evidence) for variant, evidence in variants.items()
        },
        "native_passes": passes,
        "pixels": {
            "frame": [WIDTH, HEIGHT],
            "frame_pixels": WIDTH * HEIGHT,
            "atmosphere_changed_pixels": atmosphere_changed_pixels,
            "exact_atmosphere_background_pixels": len(atmosphere_background),
            "cloud_changed_pixels_total": cloud_changed_pixels,
            "cloud_changed_pixels_on_atmosphere_background": cloud_background_changed,
            "cloud_large_delta_pixels": cloud_large_delta_pixels,
            "cloud_mean_absolute_channel_delta": (
                cloud_absolute_channel_delta / (WIDTH * HEIGHT * 3)
            ),
            "fixed_sky_roi": list(SKY_ROI),
            "fixed_sky_roi_pixels": 30000,
            "full_sky_roi_rgb": list(ENABLED_SKY_COLOR),
            "atmosphere_only_roi_rgb": list(ENABLED_SKY_COLOR),
            "no_sky_roi_rgb": list(SUPPRESSED_SKY_COLOR),
            "yellow_pixels": yellow_pixels,
        },
        "frames_sha256": {
            variant: sha256_file(evidence / "guest-door-transition-frame.ppm")
            for variant, evidence in variants.items()
        },
        "atmosphere_background_contribution_proved": True,
        "cloud_submission_proved": True,
        "cloud_background_contribution_observed": False,
        "cloud_correctness_claimed": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-sky-evidence", type=Path, required=True)
    parser.add_argument("--atmosphere-only-evidence", type=Path, required=True)
    parser.add_argument("--no-sky-evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.full_sky_evidence,
        args.atmosphere_only_evidence,
        args.no_sky_evidence,
    )
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
