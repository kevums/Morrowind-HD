#!/usr/bin/env python3
"""Verify WP1019 aligned cloud fragment-input evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "e9f19f598d05ea5f11781d59dfbd9f3987b1e4a0d167d6edf5868711dd974684"
EXPECTED_LINKED_ELF_SHA256 = "23e08a3c20b7173a45abc1e2d8b4221d7e7113902c7e5dbed5ff4a7bab62b6fc"
CONFIG_PREFIX = "OPENMW_PS3_WP1019_CLOUD_FRAGMENT_INPUTS "
RESULT_PREFIX = "OPENMW_PS3_WP1019_CLOUD_FRAGMENT_INPUTS_RESULT "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
SHADER_SOURCE = ROOT / "platform/ps3/shader_pack/sources/diagnostic_cloud_fragment_inputs.fcg"
WP1017_EVIDENCE = ROOT / "reports/runtime/wp1017-cloud-passive-contribution-rpcs3-0001"
REJECTED_V1_EVIDENCE = ROOT / "reports/runtime/wp1019-cloud-fragment-inputs-rpcs3-0001"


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
        "marker": evidence_dir / "cloud-fragment-inputs.txt",
        "pre": evidence_dir / "cloud-fragment-inputs-pre.ppm",
        "sampled_rgb": evidence_dir / "cloud-sampled-rgb.ppm",
        "sampled_alpha": evidence_dir / "cloud-sampled-alpha.ppm",
        "vertex_alpha": evidence_dir / "cloud-vertex-alpha.ppm",
        "production_rgb": evidence_dir / "cloud-production-rgb.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    wp1017_pre_path = WP1017_EVIDENCE / "cloud-passive-pre.ppm"
    wp1017_post_path = WP1017_EVIDENCE / "cloud-passive-post.ppm"
    rejected_pre_path = REJECTED_V1_EVIDENCE / "cloud-fragment-inputs-pre.ppm"
    rejected_alpha_path = REJECTED_V1_EVIDENCE / "cloud-sampled-alpha.ppm"
    rejected_vertex_path = REJECTED_V1_EVIDENCE / "cloud-vertex-alpha.ppm"
    for path in (
        *paths.values(),
        BACKEND_SOURCE,
        SHADER_SOURCE,
        wp1017_pre_path,
        wp1017_post_path,
        rejected_pre_path,
        rejected_alpha_path,
        rejected_vertex_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    marker = records[0] if len(records) == 1 else {}
    sentinels = set(stage.get("enabled_sentinels", []))

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for name in ("pre", "sampled_rgb", "sampled_alpha", "vertex_alpha", "production_rgb"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre"]
    plane_names = ("sampled_rgb", "sampled_alpha", "vertex_alpha", "production_rgb")
    plane_masks = {
        name: changed_indices(images["pre"], images[name]) for name in plane_names
    }
    union_mask = set().union(*plane_masks.values())
    intersection_mask = set.intersection(*plane_masks.values())

    sampled_alpha = images["sampled_alpha"]
    vertex_alpha = images["vertex_alpha"]
    production_rgb = images["production_rgb"]
    sampled_rgb = images["sampled_rgb"]
    alpha_values = [sampled_alpha[index * 3] for index in union_mask]
    vertex_values = [vertex_alpha[index * 3] for index in union_mask]
    alpha_products = [
        sampled_alpha[index * 3] * vertex_alpha[index * 3]
        for index in union_mask
    ]

    _, _, wp1017_pre = common.read_ppm(wp1017_pre_path)
    _, _, wp1017_post = common.read_ppm(wp1017_post_path)
    wp1017_changed = changed_indices(wp1017_pre, wp1017_post)
    wp1017_delta = common.pixel_delta(wp1017_pre, wp1017_post, width, height)
    wp1017_alpha_products = [
        sampled_alpha[index * 3] * vertex_alpha[index * 3]
        for index in wp1017_changed
    ]

    predicted_deltas: list[tuple[int, int, int]] = []
    for index, alpha_product in zip(union_mask, alpha_products):
        alpha = alpha_product / 65025.0
        offset = index * 3
        predicted_deltas.append(
            tuple(
                round(
                    production_rgb[offset + channel] * alpha
                    + images["pre"][offset + channel] * (1.0 - alpha)
                )
                - images["pre"][offset + channel]
                for channel in range(3)
            )
        )

    effective_ratios: list[float] = []
    for index in wp1017_changed:
        offset = index * 3
        for channel in (1, 2):
            denominator = (
                production_rgb[offset + channel]
                - images["pre"][offset + channel]
            )
            if denominator:
                effective_ratios.append(
                    (wp1017_post[offset + channel] - wp1017_pre[offset + channel])
                    / denominator
                )

    rejected_width, rejected_height, rejected_pre = common.read_ppm(rejected_pre_path)
    _, _, rejected_alpha = common.read_ppm(rejected_alpha_path)
    _, _, rejected_vertex = common.read_ppm(rejected_vertex_path)
    rejected_alpha_mask = changed_indices(rejected_pre, rejected_alpha)
    rejected_vertex_mask = changed_indices(rejected_pre, rejected_vertex)

    expected_hash_keys = {
        "pre": "pre_hash",
        "sampled_rgb": "sampled_rgb_hash",
        "sampled_alpha": "sampled_alpha_hash",
        "vertex_alpha": "vertex_alpha_hash",
        "production_rgb": "production_rgb_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1019"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_fragment_inputs_expected_pass") == 2
        and stage.get("cloud_fragment_inputs_same_packet") is True
        and stage.get("cloud_fragment_inputs_immutable_plane_microcodes") is True
        and stage.get("diagnostic_behavior")
        == "release_disabled_aligned_fragment_input_capture_set"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1019-cloud-fragment-inputs.enabled" in sentinels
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
        and marker.get("depth_enabled") == "1"
        and marker.get("depth_func") == "lequal"
        and marker.get("depth_write") == "disabled"
        and marker.get("cull") == "back"
        and marker.get("scissor") == "source"
        and marker.get("texture_binding") == "source"
        and marker.get("blend") == "disabled"
        and marker.get("diagnostic_output_alpha") == "one"
        and common.integer(marker, "immutable_plane_microcodes") == 1
    )
    checks["all_plane_captures_and_hashes_exact"] = (
        common.integer(marker, "pre_captured") == 1
        and int(marker.get("patch_mask", "0"), 16) == 0xF
        and int(marker.get("readback_mask", "0"), 16) == 0xF
        and int(marker.get("capture_mask", "0"), 16) == 0xF
        and all(dimensions[name] == (1280, 720) for name in dimensions)
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["four_planes_are_aligned"] = (
        [len(plane_masks[name]) for name in plane_names]
        == [385768, 385777, 385785, 385785]
        and len(union_mask) == 385785
        and len(intersection_mask) == 385760
        and bounds(union_mask, width) == [0, 0, 1279, 306]
        and all(bounds(mask, width) == [0, 0, 1279, 306] for mask in plane_masks.values())
    )
    checks["sampled_alpha_is_exact"] = (
        all(
            sampled_alpha[index * 3]
            == sampled_alpha[index * 3 + 1]
            == sampled_alpha[index * 3 + 2]
            for index in union_mask
        )
        and min(alpha_values) == 4
        and max(alpha_values) == 254
        and sum(alpha_values) == 71041200
        and len(set(alpha_values)) == 251
    )
    checks["vertex_alpha_is_exact"] = (
        all(
            vertex_alpha[index * 3]
            == vertex_alpha[index * 3 + 1]
            == vertex_alpha[index * 3 + 2]
            for index in union_mask
        )
        and min(vertex_values) == 0
        and max(vertex_values) == 255
        and sum(vertex_values) == 44816481
        and len(set(vertex_values)) == 256
    )
    checks["cloud_term_inputs_are_material"] = (
        sum(alpha_products) == 7908975005
        and sum(value > 0 for value in alpha_products) == 384899
        and sum(value >= 255 for value in alpha_products) == 382511
        and len(
            {
                tuple(sampled_rgb[index * 3 : index * 3 + 3])
                for index in union_mask
            }
        )
        == 26085
        and len(
            {
                tuple(production_rgb[index * 3 : index * 3 + 3])
                for index in union_mask
            }
        )
        == 723
    )
    checks["wp1017_pre_frame_is_byte_identical"] = (
        images["pre"] == wp1017_pre
        and common.sha256_file(paths["pre"])
        == common.sha256_file(wp1017_pre_path)
        == "ad24d0f5b9563de4f82102bbd403337f0fc0e88d46dceacf0e5b5a5c15166b2b"
    )
    checks["wp1017_one_level_set_is_strict_subset"] = (
        len(wp1017_changed) == 5346
        and wp1017_changed < union_mask
        and bounds(wp1017_changed, width) == [0, 0, 1279, 46]
        and wp1017_delta["maximum_channel_delta"] == 1
        and sum(wp1017_alpha_products) == 307227313
    )
    checks["global_inputs_do_not_explain_one_level_output"] = (
        sum(delta != (0, 0, 0) for delta in predicted_deltas) == 353697
        and len(set(predicted_deltas)) == 3166
        and len(effective_ratios) == 10692
        and 0.0058 < sum(effective_ratios) / len(effective_ratios) < 0.0059
    )
    checks["rejected_v1_torn_plane_is_excluded"] = (
        (rejected_width, rejected_height) == (1280, 720)
        and bounds(rejected_alpha_mask, rejected_width) == [0, 0, 1279, 514]
        and bounds(rejected_vertex_mask, rejected_width) == [0, 0, 1279, 306]
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    shader = SHADER_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_immutable_boundary"] = (
        "wp1019-cloud-fragment-inputs.enabled" in backend
        and "mDiagnosticCloudFragmentInputsMicrocodes" in backend
        and "immutable_plane_microcodes=1" in backend
        and "diagnosticSelector.x * sampled.xyz" in shader
        and "diagnosticSelector.z * passColor.aaa" in shader
    )
    checks["valid_frame_and_no_fatal"] = (
        paths["frame"].stat().st_size == 1280 * 720 * 3 + len(b"P6\n1280 720\n255\n")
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

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1019",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "aligned_cloud_fragment_inputs_contradict_one_level_output_exact_final_alpha_boundary_open",
        "evidence": str(evidence_dir),
        "plane_changed_pixels": {
            name: len(plane_masks[name]) for name in plane_names
        },
        "aligned_coverage": {
            "union_pixels": len(union_mask),
            "intersection_pixels": len(intersection_mask),
            "bounds": bounds(union_mask, width),
        },
        "sampled_alpha": {
            "minimum_byte": min(alpha_values),
            "maximum_byte": max(alpha_values),
            "sum": sum(alpha_values),
            "mean_byte": sum(alpha_values) / len(alpha_values),
            "unique_values": len(set(alpha_values)),
        },
        "vertex_alpha": {
            "minimum_byte": min(vertex_values),
            "maximum_byte": max(vertex_values),
            "sum": sum(vertex_values),
            "mean_byte": sum(vertex_values) / len(vertex_values),
            "unique_values": len(set(vertex_values)),
        },
        "expected_source_alpha": {
            "product_sum": sum(alpha_products),
            "mean_normalized": sum(alpha_products) / (len(alpha_products) * 65025),
            "zero_pixels": sum(value == 0 for value in alpha_products),
            "nonzero_pixels": sum(value > 0 for value in alpha_products),
            "at_least_one_over_255_pixels": sum(value >= 255 for value in alpha_products),
        },
        "wp1017_comparison": {
            "pre_frame_byte_identical": images["pre"] == wp1017_pre,
            "actual_changed_pixels": len(wp1017_changed),
            "actual_bounds": bounds(wp1017_changed, width),
            "actual_set_is_strict_subset": wp1017_changed < union_mask,
            "expected_alpha_mean_on_actual_set": sum(wp1017_alpha_products)
            / (len(wp1017_alpha_products) * 65025),
            "cpu_reference_predicted_nonzero_pixels": sum(
                delta != (0, 0, 0) for delta in predicted_deltas
            ),
            "effective_green_blue_ratio_mean": sum(effective_ratios)
            / len(effective_ratios),
        },
        "rejected_v1": {
            "evidence": str(REJECTED_V1_EVIDENCE),
            "reason": "runtime-repatched shared microcode produced a torn sampled-alpha plane",
            "sampled_alpha_bounds": bounds(rejected_alpha_mask, rejected_width),
            "vertex_alpha_bounds": bounds(rejected_vertex_mask, rejected_width),
            "accepted": False,
        },
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "pre_ppm_sha256": common.sha256_file(paths["pre"]),
        "sampled_rgb_ppm_sha256": common.sha256_file(paths["sampled_rgb"]),
        "sampled_alpha_ppm_sha256": common.sha256_file(paths["sampled_alpha"]),
        "vertex_alpha_ppm_sha256": common.sha256_file(paths["vertex_alpha"]),
        "production_rgb_ppm_sha256": common.sha256_file(paths["production_rgb"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "exact_sky_parameters_final_rgb_and_final_alpha_capture",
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
