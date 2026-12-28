#!/usr/bin/env python3
"""Verify WP1023 same-storage X8/X8/A8/A8 cloud blend evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "8b27fd37dc813e7b846526ef057fc20cbdb649ada7bf4525ef96618bcaba4984"
EXPECTED_LINKED_ELF_SHA256 = "cc3ce12ca8117b5755e0c8a4209cdb972d4e16248b78c5d8b851276b057842be"
CONFIG_PREFIX = "OPENMW_PS3_WP1023_CLOUD_A8_BLEND "
RESULT_PREFIX = "OPENMW_PS3_WP1023_CLOUD_A8_BLEND_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1019_EVIDENCE = ROOT / "reports/runtime/wp1019-cloud-fragment-inputs-rpcs3-0002"
WP1019_VERIFICATION = WP1019_EVIDENCE / "cloud-fragment-inputs-verification.json"
WP1022_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1022-cloud-production-alpha-rpcs3-0002/cloud-production-alpha-verification.json"
)


def changed_indices(reference: bytes, image: bytes) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(reference), 3)
        if reference[offset : offset + 3] != image[offset : offset + 3]
    }


def changed_deltas(reference: bytes, image: bytes) -> collections.Counter:
    deltas: collections.Counter = collections.Counter()
    for offset in range(0, len(reference), 3):
        if reference[offset : offset + 3] == image[offset : offset + 3]:
            continue
        deltas[
            tuple(
                int(image[offset + channel]) - int(reference[offset + channel])
                for channel in range(3)
            )
        ] += 1
    return deltas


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
        "marker": evidence_dir / "cloud-a8-blend.txt",
        "pre": evidence_dir / "cloud-a8-blend-pre.ppm",
        "x8_first": evidence_dir / "cloud-a8-blend-x8-first.ppm",
        "x8_repeat": evidence_dir / "cloud-a8-blend-x8-repeat.ppm",
        "a8_first": evidence_dir / "cloud-a8-blend-a8-first.ppm",
        "a8_repeat": evidence_dir / "cloud-a8-blend-a8-repeat.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    wp1019_paths = {
        "pre": WP1019_EVIDENCE / "cloud-fragment-inputs-pre.ppm",
        "sampled_rgb": WP1019_EVIDENCE / "cloud-sampled-rgb.ppm",
        "sampled_alpha": WP1019_EVIDENCE / "cloud-sampled-alpha.ppm",
        "vertex_alpha": WP1019_EVIDENCE / "cloud-vertex-alpha.ppm",
        "production_rgb": WP1019_EVIDENCE / "cloud-production-rgb.ppm",
    }
    for path in (
        *paths.values(),
        *wp1019_paths.values(),
        BACKEND_SOURCE,
        WP1019_VERIFICATION,
        WP1022_VERIFICATION,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    wp1019 = json.loads(WP1019_VERIFICATION.read_text(encoding="utf-8"))
    wp1022 = json.loads(WP1022_VERIFICATION.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    marker = records[0] if len(records) == 1 else {}
    native_draws = common.records(
        paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX
    )
    sentinels = set(stage.get("enabled_sentinels", []))

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for name in ("pre", "x8_first", "x8_repeat", "a8_first", "a8_repeat"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre"]

    comparisons = {
        "x8_first_from_pre": ("pre", "x8_first"),
        "x8_repeat_from_first": ("x8_first", "x8_repeat"),
        "a8_first_from_x8_repeat": ("x8_repeat", "a8_first"),
        "a8_repeat_from_first": ("a8_first", "a8_repeat"),
        "a8_repeat_from_pre": ("pre", "a8_repeat"),
    }
    masks = {
        name: changed_indices(images[before], images[after])
        for name, (before, after) in comparisons.items()
    }
    deltas = {
        name: common.pixel_delta(images[before], images[after], width, height)
        for name, (before, after) in comparisons.items()
    }
    palettes = {
        name: changed_deltas(images[before], images[after])
        for name, (before, after) in comparisons.items()
    }

    wp1019_images: dict[str, bytes] = {}
    for name, path in wp1019_paths.items():
        prior_width, prior_height, pixels = common.read_ppm(path)
        if (prior_width, prior_height) != (width, height):
            raise AssertionError("WP1019 dimensions drifted")
        wp1019_images[name] = pixels
    input_masks = {
        name: changed_indices(wp1019_images["pre"], wp1019_images[name])
        for name in ("sampled_rgb", "sampled_alpha", "vertex_alpha", "production_rgb")
    }
    input_union = set().union(*input_masks.values())
    standard_reference = bytearray(images["x8_repeat"])
    for index in input_union:
        offset = index * 3
        alpha = (
            wp1019_images["sampled_alpha"][offset]
            * wp1019_images["vertex_alpha"][offset]
            / 65025.0
        )
        for channel in range(3):
            standard_reference[offset + channel] = round(
                wp1019_images["production_rgb"][offset + channel] * alpha
                + images["x8_repeat"][offset + channel] * (1.0 - alpha)
            )
    standard_reference_bytes = bytes(standard_reference)
    reference_change = common.pixel_delta(
        images["x8_repeat"], standard_reference_bytes, width, height
    )
    actual_vs_reference = common.pixel_delta(
        standard_reference_bytes, images["a8_first"], width, height
    )
    exact_reference_pixels = sum(
        standard_reference_bytes[offset : offset + 3]
        == images["a8_first"][offset : offset + 3]
        for offset in range(0, len(standard_reference_bytes), 3)
    )
    exact_reference_input_pixels = sum(
        standard_reference_bytes[index * 3 : index * 3 + 3]
        == images["a8_first"][index * 3 : index * 3 + 3]
        for index in input_union
    )
    reference_absolute_errors = [
        abs(int(images["a8_first"][index * 3 + channel])
            - int(standard_reference_bytes[index * 3 + channel]))
        for index in input_union
        for channel in range(3)
    ]

    expected_hash_keys = {
        "pre": "pre_hash",
        "x8_first": "x8_first_hash",
        "x8_repeat": "x8_repeat_hash",
        "a8_first": "a8_first_hash",
        "a8_repeat": "a8_repeat_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1023"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_a8_blend_expected_pass") == 2
        and stage.get("cloud_a8_blend_same_packet") is True
        and stage.get("cloud_a8_blend_sequence") == ["x8", "x8", "a8", "a8"]
        and stage.get("cloud_a8_blend_same_storage") is True
        and stage.get("cloud_a8_blend_changed_state") == "surface_color_format_only"
        and stage.get("diagnostic_behavior")
        == "release_disabled_same_storage_surface_format_aabb"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1023-cloud-a8-blend.enabled" in sentinels
        and "wp1022-cloud-production-alpha.enabled" not in sentinels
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
    checks["same_packet_surface_format_only"] = (
        common.integer(marker, "same_packet") == 1
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and common.integer(marker, "exact_geometry") == 1
        and marker.get("sequence") == "x8,x8,a8,a8"
        and marker.get("changed_state") == "surface_color_format_only"
        and common.integer(marker, "same_storage") == 1
        and marker.get("surface_restored") == "x8r8g8b8"
    )
    checks["all_other_production_state_is_exact"] = (
        marker.get("fragment_program") == "sky"
        and marker.get("texture_binding") == "source"
        and marker.get("blend") == "enabled"
        and marker.get("blend_equation") == "add"
        and marker.get("blend_function") == "src_alpha_one_minus_src_alpha"
        and marker.get("depth_enabled") == "1"
        and marker.get("depth_func") == "lequal"
        and marker.get("depth_write") == "disabled"
        and marker.get("cull") == "back"
        and marker.get("scissor") == "source"
    )
    checks["five_readbacks_and_hashes_exact"] = (
        all(common.integer(marker, f"{name}_captured") == 1 for name in expected_hash_keys)
        and all(value == (1280, 720) for value in dimensions.values())
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["x8_duplicate_draws_are_one_level_only"] = (
        deltas["x8_first_from_pre"]["changed_pixels"] == 5347
        and deltas["x8_first_from_pre"]["difference_bounds"] == [0, 0, 1279, 46]
        and deltas["x8_first_from_pre"]["maximum_channel_delta"] == 1
        and palettes["x8_first_from_pre"] == collections.Counter({(0, -1, -1): 5347})
        and deltas["x8_repeat_from_first"] == deltas["x8_first_from_pre"]
        and palettes["x8_repeat_from_first"] == palettes["x8_first_from_pre"]
    )
    checks["a8_transition_is_material"] = (
        deltas["a8_first_from_x8_repeat"]["changed_pixels"] == 350055
        and deltas["a8_first_from_x8_repeat"]["difference_bounds"] == [0, 0, 1279, 291]
        and deltas["a8_first_from_x8_repeat"]["maximum_channel_delta"] == 123
        and len(masks["a8_first_from_x8_repeat"]
                - masks["x8_repeat_from_first"]) > 340000
    )
    checks["a8_repeat_returns_to_one_level_only"] = (
        deltas["a8_repeat_from_first"]["changed_pixels"] == 5347
        and deltas["a8_repeat_from_first"]["difference_bounds"] == [0, 0, 1279, 46]
        and deltas["a8_repeat_from_first"]["maximum_channel_delta"] == 1
        and palettes["a8_repeat_from_first"]
        == collections.Counter({(-1, -1, -1): 5347})
    )
    checks["cumulative_a8_result_is_material"] = (
        deltas["a8_repeat_from_pre"]["changed_pixels"] == 350055
        and deltas["a8_repeat_from_pre"]["difference_bounds"] == [0, 0, 1279, 291]
        and deltas["a8_repeat_from_pre"]["maximum_channel_delta"] == 122
    )
    checks["a8_result_does_not_validate_standard_alpha_reference"] = (
        wp1019_images["pre"] == images["pre"]
        and wp1019.get("passed") is True
        and wp1019.get("wp1017_comparison", {}).get(
            "cpu_reference_predicted_nonzero_pixels"
        ) == 353697
        and reference_change["changed_pixels"] == 353697
        and actual_vs_reference["maximum_channel_delta"] >= 240
        and exact_reference_input_pixels < 50000
        and sum(reference_absolute_errors) / len(reference_absolute_errors) > 40.0
    )
    checks["wp1022_material_production_alpha_is_retained"] = (
        wp1022.get("passed") is True
        and wp1022.get("production_alpha", {}).get("changed_pixels") == 384463
        and wp1022.get("physical_ps3_evidence") is False
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_same_storage_boundary"] = (
        "wp1023-cloud-a8-blend.enabled" in backend
        and "bindObservedMainSurface(GCM_SURFACE_X8R8G8B8)" in backend
        and "bindObservedMainSurface(GCM_SURFACE_A8R8G8B8)" in backend
        and "changed_state=surface_color_format_only" in backend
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
        "work_package": "WP-1023",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "surface_format_transition_material_blend_correctness_unresolved",
        "evidence": str(evidence_dir),
        "comparisons": deltas,
        "set_relationships": {
            "x8_first_pixels": len(masks["x8_first_from_pre"]),
            "x8_repeat_pixels": len(masks["x8_repeat_from_first"]),
            "a8_transition_pixels": len(masks["a8_first_from_x8_repeat"]),
            "a8_repeat_pixels": len(masks["a8_repeat_from_first"]),
            "a8_transition_new_vs_x8_repeat_pixels": len(
                masks["a8_first_from_x8_repeat"] - masks["x8_repeat_from_first"]
            ),
            "x8_duplicate_masks_equal": (
                masks["x8_first_from_pre"] == masks["x8_repeat_from_first"]
            ),
            "a8_repeat_equals_x8_repeat_mask": (
                masks["a8_repeat_from_first"] == masks["x8_repeat_from_first"]
            ),
        },
        "delta_palettes": {
            name: {",".join(map(str, key)): value for key, value in palette.items()}
            for name, palette in palettes.items()
            if name != "a8_first_from_x8_repeat" and name != "a8_repeat_from_pre"
        },
        "standard_alpha_reference": {
            "aligned_input_pixels": len(input_union),
            "predicted_changed_pixels": reference_change["changed_pixels"],
            "predicted_bounds": reference_change["difference_bounds"],
            "actual_vs_reference": actual_vs_reference,
            "exact_pixels_all_frame": exact_reference_pixels,
            "exact_pixels_aligned_inputs": exact_reference_input_pixels,
            "mean_absolute_channel_error_aligned_inputs": (
                sum(reference_absolute_errors) / len(reference_absolute_errors)
            ),
            "maximum_absolute_channel_error_aligned_inputs": max(
                reference_absolute_errors
            ),
            "validates_standard_alpha_blending": False,
        },
        "surface_format_transition_is_causal_for_material_change": True,
        "a8_is_proved_correct_source_alpha_blending": False,
        "transition_vs_draw_attribution": "open_requires_rebind_only_capture",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        **{
            f"{name}_ppm_sha256": common.sha256_file(paths[name])
            for name in ("pre", "x8_first", "x8_repeat", "a8_first", "a8_repeat")
        },
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "same_storage_surface_rebind_only_capture_before_and_after_exact_a8_blend_draw",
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
