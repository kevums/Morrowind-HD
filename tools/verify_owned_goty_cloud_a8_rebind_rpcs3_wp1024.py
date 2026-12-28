#!/usr/bin/env python3
"""Verify WP1024 cloud surface-rebind versus draw evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "01705262ae9c033540b8605592dfde9d59bf71cdfbeda1b179b333f5ea821d92"
EXPECTED_LINKED_ELF_SHA256 = "7cd1642a46fae203f3fe480deca1da30724265625960922f913d44f79843d06d"
CONFIG_PREFIX = "OPENMW_PS3_WP1024_CLOUD_A8_REBIND "
RESULT_PREFIX = "OPENMW_PS3_WP1024_CLOUD_A8_REBIND_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1022_EVIDENCE = ROOT / "reports/runtime/wp1022-cloud-production-alpha-rpcs3-0002"
WP1022_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1022-cloud-production-alpha-rpcs3-0002/cloud-production-alpha-verification.json"
)
WP1023_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1023-cloud-a8-blend-rpcs3-0001/cloud-a8-blend-verification.json"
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


def compare_images(
    reference: bytes, image: bytes, indices: set[int]
) -> dict[str, int | float]:
    errors = [
        abs(int(image[index * 3 + channel]) - int(reference[index * 3 + channel]))
        for index in indices
        for channel in range(3)
    ]
    exact = sum(
        reference[index * 3 : index * 3 + 3]
        == image[index * 3 : index * 3 + 3]
        for index in indices
    )
    return {
        "pixels": len(indices),
        "exact_pixels": exact,
        "mean_absolute_channel_error": sum(errors) / len(errors),
        "maximum_absolute_channel_error": max(errors),
    }


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-a8-rebind.txt",
        "pre": evidence_dir / "cloud-a8-rebind-pre.ppm",
        "a8_rebind": evidence_dir / "cloud-a8-rebind-only.ppm",
        "a8_first": evidence_dir / "cloud-a8-first-draw.ppm",
        "a8_repeat": evidence_dir / "cloud-a8-repeat-draw.ppm",
        "x8_rebind": evidence_dir / "cloud-x8-rebind-only.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    wp1022_paths = {
        "pre_rgb": WP1022_EVIDENCE / "cloud-production-pre-rgb.ppm",
        "zero_rgb": WP1022_EVIDENCE / "cloud-production-zero-rgb.ppm",
        "post_rgb": WP1022_EVIDENCE / "cloud-production-post-rgb.ppm",
        "post_alpha": WP1022_EVIDENCE / "cloud-production-post-alpha.ppm",
    }
    for path in (
        *paths.values(),
        *wp1022_paths.values(),
        BACKEND_SOURCE,
        WP1022_VERIFICATION,
        WP1023_VERIFICATION,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    wp1022 = json.loads(WP1022_VERIFICATION.read_text(encoding="utf-8"))
    wp1023 = json.loads(WP1023_VERIFICATION.read_text(encoding="utf-8"))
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
    for name in ("pre", "a8_rebind", "a8_first", "a8_repeat", "x8_rebind"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre"]
    comparisons = {
        "a8_rebind_from_pre": ("pre", "a8_rebind"),
        "a8_first_from_rebind": ("a8_rebind", "a8_first"),
        "a8_repeat_from_first": ("a8_first", "a8_repeat"),
        "x8_rebind_from_a8_repeat": ("a8_repeat", "x8_rebind"),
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

    wp1022_images: dict[str, bytes] = {}
    for name, path in wp1022_paths.items():
        prior_width, prior_height, pixels = common.read_ppm(path)
        if (prior_width, prior_height) != (width, height):
            raise AssertionError("WP1022 dimensions drifted")
        wp1022_images[name] = pixels
    production_coverage = changed_indices(
        wp1022_images["zero_rgb"], wp1022_images["post_rgb"]
    )
    standard_reference = bytearray(images["a8_rebind"])
    for index in production_coverage:
        offset = index * 3
        alpha = wp1022_images["post_alpha"][offset] / 255.0
        for channel in range(3):
            standard_reference[offset + channel] = round(
                wp1022_images["post_rgb"][offset + channel] * alpha
                + images["a8_rebind"][offset + channel] * (1.0 - alpha)
            )
    standard_reference_bytes = bytes(standard_reference)
    standard_reference_delta = common.pixel_delta(
        images["a8_rebind"], standard_reference_bytes, width, height
    )
    standard_comparison = compare_images(
        standard_reference_bytes, images["a8_first"], production_coverage
    )
    production_rgb_comparison = compare_images(
        wp1022_images["post_rgb"], images["a8_first"], production_coverage
    )

    expected_hash_keys = {
        "pre": "pre_hash",
        "a8_rebind": "a8_rebind_only_hash",
        "a8_first": "a8_first_draw_hash",
        "a8_repeat": "a8_repeat_draw_hash",
        "x8_rebind": "x8_rebind_only_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1024"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_a8_rebind_expected_pass") == 2
        and stage.get("cloud_a8_rebind_same_packet") is True
        and stage.get("cloud_a8_rebind_sequence")
        == ["x8_pre", "a8_rebind", "a8_draw", "a8_repeat", "x8_rebind"]
        and stage.get("cloud_a8_rebind_draws_after_rebind") == [0, 0, 1, 2, 2]
        and stage.get("cloud_a8_rebind_same_storage") is True
        and stage.get("cloud_a8_rebind_changed_state") == "surface_color_format_only"
        and stage.get("diagnostic_behavior")
        == "release_disabled_rebind_only_and_draw_capture"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1024-cloud-a8-rebind.enabled" in sentinels
        and "wp1023-cloud-a8-blend.enabled" not in sentinels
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
    checks["same_packet_rebind_draw_sequence"] = (
        common.integer(marker, "same_packet") == 1
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and common.integer(marker, "exact_geometry") == 1
        and marker.get("sequence")
        == "x8_pre,a8_rebind,a8_draw,a8_repeat,x8_rebind"
        and marker.get("draws_after_rebind") == "0,0,1,2,2"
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
        all(common.integer(marker, f"{name}_captured") == 1 for name in (
            "pre", "a8_rebind_only", "a8_first_draw", "a8_repeat_draw",
            "x8_rebind_only",
        ))
        and all(value == (1280, 720) for value in dimensions.values())
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["a8_rebind_only_is_bit_identical"] = (
        images["pre"] == images["a8_rebind"]
        and deltas["a8_rebind_from_pre"]["changed_pixels"] == 0
    )
    checks["first_a8_draw_is_material"] = (
        deltas["a8_first_from_rebind"]["changed_pixels"] == 330486
        and deltas["a8_first_from_rebind"]["difference_bounds"]
        == [0, 0, 1279, 273]
        and deltas["a8_first_from_rebind"]["maximum_channel_delta"] == 38
    )
    checks["a8_repeat_returns_to_one_level_only"] = (
        deltas["a8_repeat_from_first"]["changed_pixels"] == 15899
        and deltas["a8_repeat_from_first"]["difference_bounds"] == [0, 0, 1279, 51]
        and deltas["a8_repeat_from_first"]["maximum_channel_delta"] == 1
        and palettes["a8_repeat_from_first"]
        == collections.Counter({(-1, -1, -1): 14932, (0, -1, -1): 967})
    )
    checks["x8_rebind_only_is_bit_identical"] = (
        images["a8_repeat"] == images["x8_rebind"]
        and deltas["x8_rebind_from_a8_repeat"]["changed_pixels"] == 0
    )
    checks["standard_alpha_reference_matches_within_one_lsb"] = (
        wp1022_images["pre_rgb"] == images["pre"]
        and wp1022_images["zero_rgb"] == images["pre"]
        and standard_reference_delta["changed_pixels"] == 330662
        and standard_reference_delta["difference_bounds"] == [0, 0, 1279, 273]
        and standard_comparison["exact_pixels"] == 295437
        and 0.089 < standard_comparison["mean_absolute_channel_error"] < 0.090
        and standard_comparison["maximum_absolute_channel_error"] == 1
    )
    checks["wp1023_transition_draw_attribution_is_resolved"] = (
        wp1023.get("passed") is True
        and wp1023.get("transition_vs_draw_attribution")
        == "open_requires_rebind_only_capture"
        and wp1023.get("surface_format_transition_is_causal_for_material_change")
        is True
        and images["pre"] == images["a8_rebind"]
        and images["a8_repeat"] == images["x8_rebind"]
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
    checks["release_disabled_rebind_only_boundary"] = (
        "wp1024-cloud-a8-rebind.enabled" in backend
        and "draws_after_rebind=0,0,1,2,2" in backend
        and "Wp1024CloudA8RebindOnlyImagePath" in backend
        and "Wp1024CloudX8RebindOnlyImagePath" in backend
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
        "work_package": "WP-1024",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "a8_rebind_noop_first_a8_draw_matches_standard_alpha_within_one_lsb",
        "evidence": str(evidence_dir),
        "comparisons": deltas,
        "set_relationships": {
            "first_a8_draw_pixels": len(masks["a8_first_from_rebind"]),
            "a8_repeat_pixels": len(masks["a8_repeat_from_first"]),
            "a8_repeat_is_strict_subset_of_first_draw": (
                masks["a8_repeat_from_first"] < masks["a8_first_from_rebind"]
            ),
        },
        "a8_repeat_delta_palette": {
            ",".join(map(str, key)): value
            for key, value in palettes["a8_repeat_from_first"].items()
        },
        "standard_alpha_reference": {
            "source": "WP1022 directly captured production RGB and alpha",
            "production_coverage_pixels": len(production_coverage),
            "predicted_changed_pixels": standard_reference_delta["changed_pixels"],
            "predicted_bounds": standard_reference_delta["difference_bounds"],
            **standard_comparison,
            "actual_changed_pixels": deltas["a8_first_from_rebind"]["changed_pixels"],
            "changed_pixel_count_difference": (
                standard_reference_delta["changed_pixels"]
                - deltas["a8_first_from_rebind"]["changed_pixels"]
            ),
            "validates_standard_alpha_blending_within_one_lsb": True,
        },
        "production_rgb_direct_comparison": production_rgb_comparison,
        "a8_rebind_changes_rgb": False,
        "first_a8_draw_causes_material_change": True,
        "x8_rebind_changes_rgb": False,
        "a8_is_proved_source_alpha_blending_within_one_lsb": True,
        "transition_vs_draw_attribution": "resolved_material_change_occurs_on_first_a8_draw",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        **{
            f"{name}_ppm_sha256": common.sha256_file(paths[name])
            for name in ("pre", "a8_rebind", "a8_first", "a8_repeat", "x8_rebind")
        },
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "ordinary_main_display_a8_production_path_without_diagnostic_draw",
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
