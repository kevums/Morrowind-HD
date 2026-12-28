#!/usr/bin/env python3
"""Verify WP1005 same-EBOOT cloud front-face compensation A/B evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import verify_owned_goty_sky_native_rpcs3_wp1000 as verify_wp1000
import verify_owned_goty_sky_pixel_ab_rpcs3_wp1001 as verify_wp1001


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "eab0a7ba880f812c33d022344bf0bccc9ae7e24e06506a360e028ad6048f9ab6"
EXPECTED_LINKED_ELF_SHA256 = "af387e7a25b99111f112cf4c54818c4904e6a042a805065ba20467fa317878f3"
PAIR_ROOT = (
    ROOT / "artifacts/diagnostics/wp1005-owned-goty-cloud-front-face-ab-rpcs3-v1"
)
PAIR_RESULT = PAIR_ROOT / "result.json"
FRONT_PREFIX = "OPENMW_PS3_WP1005_CLOUD_FRONT_FACE_DRAW "
RASTER_PREFIX = "OPENMW_PS3_WP1004_CLOUD_RASTER_DRAW "
CLOUD_PREFIX = "OPENMW_PS3_WP1003_CLOUD_DRAW "
SINK_SOURCE = ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def one_record(path: Path, prefix: str) -> dict[str, str]:
    records = verify_wp1000.records(path.read_text(encoding="utf-8"), prefix)
    if len(records) != 1:
        raise ValueError(f"Expected one {prefix.strip()} record in {path}")
    return records[0]


def integer(record: dict[str, str], key: str) -> int:
    return int(record[key])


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


def verify(control_dir: Path, compensated_dir: Path) -> dict[str, object]:
    control_dir = control_dir.resolve(strict=True)
    compensated_dir = compensated_dir.resolve(strict=True)
    variants = {"control": control_dir, "compensated": compensated_dir}
    required = [PAIR_RESULT, SINK_SOURCE]
    for variant, evidence in variants.items():
        required.extend(
            (
                PAIR_ROOT / variant / "result.json",
                evidence / "result.json",
                evidence / "TTY.log",
                evidence / "guest-door-transition-frame.ppm",
                evidence / "cloud-front-face.txt",
                evidence / "cloud-raster-candidates.txt",
                evidence / "cloud-contract.txt",
                evidence / "sky-native-submission.txt",
            )
        )
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    pair = json.loads(PAIR_RESULT.read_text(encoding="utf-8"))
    stages = {
        variant: json.loads(
            (PAIR_ROOT / variant / "result.json").read_text(encoding="utf-8")
        )
        for variant in variants
    }
    results = {
        variant: json.loads(
            (evidence / "result.json").read_text(encoding="utf-8")
        )
        for variant, evidence in variants.items()
    }
    fronts = {
        variant: one_record(evidence / "cloud-front-face.txt", FRONT_PREFIX)
        for variant, evidence in variants.items()
    }
    rasters = {
        variant: one_record(
            evidence / "cloud-raster-candidates.txt", RASTER_PREFIX
        )
        for variant, evidence in variants.items()
    }
    clouds = {
        variant: one_record(evidence / "cloud-contract.txt", CLOUD_PREFIX)
        for variant, evidence in variants.items()
    }
    native = {
        variant: verify_wp1000.records(
            (evidence / "sky-native-submission.txt").read_text(encoding="utf-8"),
            verify_wp1000.NATIVE_DRAW_PREFIX,
        )
        for variant, evidence in variants.items()
    }
    frames = {
        variant: verify_wp1001.read_ppm(
            evidence / "guest-door-transition-frame.ppm"
        )
        for variant, evidence in variants.items()
    }

    control_pixels = list(verify_wp1001.pixels(frames["control"]))
    compensated_pixels = list(verify_wp1001.pixels(frames["compensated"]))
    changed_pixels = 0
    changed_world_region_pixels = 0
    absolute_channel_delta = 0
    max_channel_delta = 0
    x_min = verify_wp1001.WIDTH
    y_min = verify_wp1001.HEIGHT
    x_max = -1
    y_max = -1
    for index, (control, compensated) in enumerate(
        zip(control_pixels, compensated_pixels)
    ):
        delta = tuple(b - a for a, b in zip(control, compensated))
        magnitude = max(abs(value) for value in delta)
        absolute_channel_delta += sum(abs(value) for value in delta)
        max_channel_delta = max(max_channel_delta, magnitude)
        if magnitude == 0:
            continue
        changed_pixels += 1
        x = index % verify_wp1001.WIDTH
        y = index // verify_wp1001.WIDTH
        if y < 540:
            changed_world_region_pixels += 1
        x_min = min(x_min, x)
        x_max = max(x_max, x)
        y_min = min(y_min, y)
        y_max = max(y_max, y)
    roi_colors = {
        variant: Counter(verify_wp1001.roi_pixels(frame, verify_wp1001.SKY_ROI))
        for variant, frame in frames.items()
    }
    dominant_frame_colors = {
        variant: Counter(frame_pixels).most_common(5)
        for variant, frame_pixels in (
            ("control", control_pixels),
            ("compensated", compensated_pixels),
        )
    }

    control_front = fronts["control"]
    compensated_front = fronts["compensated"]
    control_raster = rasters["control"]
    compensated_raster = rasters["compensated"]
    checks: dict[str, bool] = {}
    checks["paired_stage_contract"] = (
        pair.get("work_package") == "WP-1005"
        and pair.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and pair.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and pair.get("normalized_common_payload_files") == 385
        and pair.get("owner_content_hashes_match") is True
        and pair.get("variant_stage_differences")
        == {
            "control": [],
            "compensated": [
                "USRDIR/openmw/wp1005-cloud-front-face-compensation.enabled"
            ],
        }
        and pair.get("physical_hardware_target") is False
    )
    checks["variant_stage_contracts"] = (
        stages["control"].get("ab_variant") == "control"
        and stages["control"].get("cloud_front_face_compensation_enabled") is False
        and stages["compensated"].get("ab_variant") == "compensated"
        and stages["compensated"].get("cloud_front_face_compensation_enabled") is True
        and all(
            stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            and stage.get("production_behavior_changed") is False
            for stage in stages.values()
        )
    )
    checks["ordinary_routes_pass"] = all(
        valid_route(result) for result in results.values()
    )
    checks["front_face_pair_is_exact"] = (
        integer(control_front, "compensation") == 0
        and integer(control_front, "source_front_winding") == 0
        and integer(control_front, "applied_front_winding") == 0
        and integer(compensated_front, "compensation") == 1
        and integer(compensated_front, "source_front_winding") == 0
        and integer(compensated_front, "applied_front_winding") == 1
        and integer(control_front, "cull_mode") == 2
        and integer(compensated_front, "cull_mode") == 2
    )
    checks["geometry_and_window_winding_are_stable"] = all(
        control_raster[key] == compensated_raster[key]
        for key in (
            "triangles",
            "visible_triangles",
            "window_cw",
            "window_ccw",
            "degenerate",
            "area_min",
            "area_max",
            "visible_alpha_triangles",
        )
    )
    checks["compensation_restores_raster_candidates"] = (
        integer(control_raster, "front_facing") == 0
        and integer(control_raster, "back_facing") == 21
        and integer(control_raster, "culled") == 21
        and integer(control_raster, "raster_candidates") == 0
        and integer(control_raster, "raster_alpha_candidates") == 0
        and integer(compensated_raster, "front_facing") == 21
        and integer(compensated_raster, "back_facing") == 0
        and integer(compensated_raster, "culled") == 0
        and integer(compensated_raster, "raster_candidates") == 21
        and integer(compensated_raster, "raster_alpha_candidates") == 21
    )
    checks["both_submit_exact_sky_passes"] = all(
        len(draws) == 2
        and [integer(record, "sky_pass") for record in draws] == [0, 2]
        and all(integer(record, "submitted") == 1 for record in draws)
        for draws in native.values()
    )
    atmosphere_emission = {
        variant: draws[0]["emission"] for variant, draws in native.items()
    }
    dynamic_inputs_differ = (
        atmosphere_emission["control"] != atmosphere_emission["compensated"]
        and clouds["control"]["alpha_sum"] != clouds["compensated"]["alpha_sum"]
        and clouds["control"]["transformed_uv_min"]
        != clouds["compensated"]["transformed_uv_min"]
    )
    checks["dynamic_sky_inputs_are_explicitly_confounded"] = dynamic_inputs_differ
    checks["paired_frames_differ_but_are_not_attributed"] = (
        changed_pixels > 0
        and changed_world_region_pixels > 0
        and max_channel_delta > 0
        and dynamic_inputs_differ
    )
    source = SINK_SOURCE.read_text(encoding="utf-8")
    checks["static_release_disabled_cloud_only_boundary"] = all(
        marker in source
        for marker in (
            "Wp1005CloudFrontFaceTraceSentinelPath",
            "Wp1005CloudFrontFaceCompensationSentinelPath",
            "packet.skyPass != 2",
            "applyWp1005CloudFrontFaceCompensation(packet);",
            "packet.frontWinding = packet.frontWinding",
            "traceWp1005CloudFrontFace(packet, wp1005SourceFrontWinding);",
        )
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1005",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": (
            "front_face_compensation_restores_21_cloud_raster_candidates_"
            "frame_delta_confounded_by_dynamic_sky"
        ),
        "evidence": {variant: str(path) for variant, path in variants.items()},
        "raster_pair": {
            "control": {
                "source_front_winding": integer(control_front, "source_front_winding"),
                "applied_front_winding": integer(control_front, "applied_front_winding"),
                "culled": integer(control_raster, "culled"),
                "raster_candidates": integer(control_raster, "raster_candidates"),
                "raster_alpha_candidates": integer(
                    control_raster, "raster_alpha_candidates"
                ),
            },
            "compensated": {
                "source_front_winding": integer(
                    compensated_front, "source_front_winding"
                ),
                "applied_front_winding": integer(
                    compensated_front, "applied_front_winding"
                ),
                "culled": integer(compensated_raster, "culled"),
                "raster_candidates": integer(
                    compensated_raster, "raster_candidates"
                ),
                "raster_alpha_candidates": integer(
                    compensated_raster, "raster_alpha_candidates"
                ),
            },
            "stable_visible_triangles": integer(control_raster, "visible_triangles"),
            "stable_window_clockwise": integer(control_raster, "window_cw"),
        },
        "dynamic_input_confounds": {
            "atmosphere_emission": atmosphere_emission,
            "cloud_alpha_sum": {
                variant: integer(cloud, "alpha_sum")
                for variant, cloud in clouds.items()
            },
            "cloud_transformed_uv_min": {
                variant: cloud["transformed_uv_min"]
                for variant, cloud in clouds.items()
            },
        },
        "pixels": {
            "frame": [verify_wp1001.WIDTH, verify_wp1001.HEIGHT],
            "changed_pixels": changed_pixels,
            "changed_world_region_pixels": changed_world_region_pixels,
            "difference_bounds": [x_min, y_min, x_max, y_max],
            "mean_absolute_channel_delta": (
                absolute_channel_delta
                / (verify_wp1001.WIDTH * verify_wp1001.HEIGHT * 3)
            ),
            "max_channel_delta": max_channel_delta,
            "fixed_sky_roi": list(verify_wp1001.SKY_ROI),
            "fixed_sky_roi_colors": {
                variant: [
                    {"rgb": list(color), "pixels": count}
                    for color, count in counter.most_common(5)
                ]
                for variant, counter in roi_colors.items()
            },
            "dominant_frame_colors": {
                variant: [
                    {"rgb": list(color), "pixels": count}
                    for color, count in entries
                ]
                for variant, entries in dominant_frame_colors.items()
            },
        },
        "frames_sha256": {
            variant: sha256_file(path / "guest-door-transition-frame.ppm")
            for variant, path in variants.items()
        },
        "raster_candidate_repair_proved": True,
        "cloud_framebuffer_contribution_proved": False,
        "same_run_frozen_state_pixel_ab_required": True,
        "production_behavior_changed": False,
        "correct_sky_rendering_claimed": False,
        "correct_exterior_rendering_claimed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-evidence", type=Path, required=True)
    parser.add_argument("--compensated-evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.control_evidence, args.compensated_evidence)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
