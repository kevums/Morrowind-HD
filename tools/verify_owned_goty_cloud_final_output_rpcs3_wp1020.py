#!/usr/bin/env python3
"""Verify WP1020 same-run cloud final-output and production-blend evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "ee00ec04ae9a656acf20fb25a893bb23a1744e2215734c03ebac0c0523fb2735"
EXPECTED_LINKED_ELF_SHA256 = "efaa088623f71090ed5280f3ba10f4cfe52bf7a1c1cb7a0d19607f74ef3191b6"
CONFIG_PREFIX = "OPENMW_PS3_WP1020_CLOUD_FINAL_OUTPUT "
RESULT_PREFIX = "OPENMW_PS3_WP1020_CLOUD_FINAL_OUTPUT_RESULT "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
SHADER_SOURCE = (
    ROOT / "platform/ps3/shader_pack/sources/diagnostic_cloud_final_output.fcg"
)
INCOMPLETE_V1_EVIDENCE = (
    ROOT / "reports/runtime/wp1020-cloud-final-output-rpcs3-0001"
)


def changed_indices(reference: bytes, image: bytes) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(reference), 3)
        if reference[offset : offset + 3] != image[offset : offset + 3]
    }


def bounds(indices: set[int], width: int) -> list[int] | None:
    if not indices:
        return None
    xs = [index % width for index in indices]
    ys = [index // width for index in indices]
    return [min(xs), min(ys), max(xs), max(ys)]


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-final-output.txt",
        "pre": evidence_dir / "cloud-final-output-pre.ppm",
        "blended": evidence_dir / "cloud-blended-production.ppm",
        "parameters": evidence_dir / "cloud-parameters-alpha.ppm",
        "exact_rgb": evidence_dir / "cloud-exact-production-rgb.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    incomplete_v1_marker = INCOMPLETE_V1_EVIDENCE / "cloud-final-output.txt"
    incomplete_v1_blended = INCOMPLETE_V1_EVIDENCE / "cloud-blended-production.ppm"
    for path in (*paths.values(), BACKEND_SOURCE, SHADER_SOURCE, incomplete_v1_marker):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(
        paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX
    )
    marker = records[0] if len(records) == 1 else {}
    sentinels = set(stage.get("enabled_sentinels", []))

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for name in ("pre", "blended", "parameters", "exact_rgb"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre"]
    blended_mask = changed_indices(images["pre"], images["blended"])
    parameter_mask = changed_indices(images["pre"], images["parameters"])
    exact_rgb_from_pre_mask = changed_indices(images["pre"], images["exact_rgb"])
    exact_draw_mask = changed_indices(images["parameters"], images["exact_rgb"])
    diagnostic_union = parameter_mask | exact_draw_mask
    diagnostic_intersection = parameter_mask & exact_draw_mask

    texture_weights = [images["parameters"][index * 3] for index in parameter_mask]
    opacities = [images["parameters"][index * 3 + 1] for index in parameter_mask]
    final_alphas = [images["parameters"][index * 3 + 2] for index in parameter_mask]
    exact_rgb_colors = {
        tuple(images["exact_rgb"][index * 3 : index * 3 + 3])
        for index in diagnostic_intersection
    }

    predicted_changed = 0
    maximum_predicted_delta = 0
    for index in diagnostic_intersection:
        offset = index * 3
        alpha = images["parameters"][offset + 2] / 255.0
        changed = False
        for channel in range(3):
            destination = images["pre"][offset + channel]
            source = images["exact_rgb"][offset + channel]
            predicted = round(source * alpha + destination * (1.0 - alpha))
            delta = abs(predicted - destination)
            maximum_predicted_delta = max(maximum_predicted_delta, delta)
            changed = changed or delta != 0
        predicted_changed += changed

    expected_hash_keys = {
        "pre": "pre_hash",
        "blended": "blended_production_hash",
        "parameters": "parameters_alpha_hash",
        "exact_rgb": "exact_rgb_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1020"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_final_output_expected_pass") == 2
        and stage.get("cloud_final_output_same_packet") is True
        and stage.get("diagnostic_behavior")
        == "release_disabled_exact_cloud_final_output_capture"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1020-cloud-final-output.enabled" in sentinels
    )
    checks["ordinary_supported_route"] = (
        base.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and base.get("passed") is True
        and base.get("wp961_gate_passed") is True
        and base.get("wp961_destination_grid_x") == 16
        and base.get("wp961_destination_grid_y") == 4
        and base.get("wp961_post_transition_frame_world_draws") == 11
        and base.get("fatal_lines") == 0
        and base.get("cell_enomem_lines") == 0
    )
    checks["one_enabled_one_shot_record"] = (
        len(configs) == 1
        and common.integer(configs[0], "enabled") == 1
        and len(records) == 1
    )
    checks["same_packet_render_contract"] = (
        common.integer(marker, "same_packet") == 1
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and common.integer(marker, "exact_geometry") == 1
        and common.integer(marker, "late_depth_reassert_each_draw") == 1
        and common.integer(marker, "late_scissor_reassert_each_draw") == 1
        and marker.get("depth_enabled") == "1"
        and marker.get("depth_func") == "lequal"
        and marker.get("depth_write") == "disabled"
        and marker.get("cull") == "back"
        and marker.get("scissor") == "source"
        and marker.get("texture_binding") == "source"
        and marker.get("blended_production_blend") == "enabled"
        and marker.get("diagnostic_planes_blend") == "disabled"
        and marker.get("production_fragment") == "sky"
    )
    checks["all_captures_and_hashes_exact"] = (
        common.integer(marker, "pre_captured") == 1
        and common.integer(marker, "blended_production_captured") == 1
        and common.integer(marker, "parameters_alpha_captured") == 1
        and common.integer(marker, "exact_rgb_captured") == 1
        and all(dimensions[name] == (1280, 720) for name in dimensions)
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["same_run_production_blend_is_exact_noop"] = (
        images["pre"] == images["blended"]
        and not blended_mask
        and common.sha256_file(paths["pre"]) == common.sha256_file(paths["blended"])
    )
    checks["diagnostic_planes_are_aligned"] = (
        len(parameter_mask) == 385785
        and len(exact_draw_mask) == 475540
        and len(exact_rgb_from_pre_mask) == 475540
        and parameter_mask < exact_draw_mask
        and len(diagnostic_union) == 475540
        and len(diagnostic_intersection) == 385785
        and bounds(diagnostic_intersection, width) == [0, 0, 1279, 306]
        and bounds(exact_draw_mask - parameter_mask, width)
        == [0, 399, 1023, 517]
    )
    checks["runtime_sky_parameters_are_exact"] = (
        texture_weights
        and min(texture_weights) == max(texture_weights) == 255
        and min(opacities) == max(opacities) == 255
    )
    checks["runtime_final_alpha_is_material"] = (
        min(final_alphas) == 0
        and max(final_alphas) == 143
        and len(set(final_alphas)) == 144
        and sum(value > 0 for value in final_alphas) == 320342
    )
    checks["exact_production_rgb_is_material"] = (
        len(exact_rgb_colors) > 100
        and all(any(component for component in color) for color in exact_rgb_colors)
    )
    checks["cpu_reference_contradicts_blended_noop"] = (
        predicted_changed > 200000 and maximum_predicted_delta > 10
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    shader = SHADER_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_diagnostic_boundary"] = (
        "wp1020-cloud-final-output.enabled" in backend
        and "Wp1020CloudBlendedProductionImagePath" in backend
        and "blended_production_blend=enabled" in backend
        and "float textureWeight = skyParameters.x" in shader
        and "sampled.a * passColor.a * opacity" in shader
        and "color = float4(textureWeight, opacity, finalColor.a, 1.0)" in shader
    )
    incomplete_v1_marker_text = incomplete_v1_marker.read_text(encoding="utf-8")
    checks["incomplete_v1_is_not_accepted"] = (
        not incomplete_v1_blended.exists()
        and "blended_production_captured" not in incomplete_v1_marker_text
    )
    checks["valid_frame_and_no_fatal"] = (
        paths["frame"].stat().st_size
        == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
        and not any(
            fatal.casefold() in tty.casefold()
            for fatal in (
                "OPENMW_PS3_FATAL",
                "Segmentation fault",
                "Unhandled exception",
                "std::bad_alloc",
            )
        )
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("production_behavior_changed") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1020",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "production_blend_enable_before_rebind_is_exact_noop_late_blend_and_fragment_coverage_ordering_open",
        "evidence": str(evidence_dir),
        "coverage": {
            "blended_changed_pixels": len(blended_mask),
            "parameters_changed_pixels": len(parameter_mask),
            "exact_rgb_from_pre_changed_pixels": len(exact_rgb_from_pre_mask),
            "exact_draw_changed_pixels": len(exact_draw_mask),
            "diagnostic_union_pixels": len(diagnostic_union),
            "diagnostic_intersection_pixels": len(diagnostic_intersection),
            "parameter_bounds": bounds(parameter_mask, width),
            "exact_draw_bounds": bounds(exact_draw_mask, width),
            "exact_only_bounds": bounds(exact_draw_mask - parameter_mask, width),
        },
        "sky_parameters": {
            "texture_weight_minimum_byte": min(texture_weights),
            "texture_weight_maximum_byte": max(texture_weights),
            "opacity_minimum_byte": min(opacities),
            "opacity_maximum_byte": max(opacities),
        },
        "final_alpha": {
            "minimum_byte": min(final_alphas),
            "maximum_byte": max(final_alphas),
            "sum": sum(final_alphas),
            "mean_byte": sum(final_alphas) / len(final_alphas),
            "nonzero_pixels": sum(value > 0 for value in final_alphas),
            "unique_values": len(set(final_alphas)),
        },
        "exact_production_rgb": {
            "minimum": [
                min(
                    images["exact_rgb"][index * 3 + channel]
                    for index in diagnostic_intersection
                )
                for channel in range(3)
            ],
            "maximum": [
                max(
                    images["exact_rgb"][index * 3 + channel]
                    for index in diagnostic_intersection
                )
                for channel in range(3)
            ],
            "unique_colors": len(exact_rgb_colors),
        },
        "cpu_reference": {
            "predicted_changed_pixels": predicted_changed,
            "maximum_predicted_channel_delta": maximum_predicted_delta,
            "observed_changed_pixels": len(blended_mask),
        },
        "incomplete_v1": {
            "evidence": str(INCOMPLETE_V1_EVIDENCE),
            "reason": "no same-run blended-production capture",
            "accepted": False,
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "pre_ppm_sha256": common.sha256_file(paths["pre"]),
        "blended_ppm_sha256": common.sha256_file(paths["blended"]),
        "parameters_ppm_sha256": common.sha256_file(paths["parameters"]),
        "exact_rgb_ppm_sha256": common.sha256_file(paths["exact_rgb"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_submit_late_blend_enable_reassert_ab",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--stage-result", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir, args.stage_result)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
