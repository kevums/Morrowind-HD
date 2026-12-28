#!/usr/bin/env python3
"""Verify WP1022 production cloud framebuffer-alpha evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "f40d29e3ee26c38321f9036d6b38d7530549a624caa9563c60195c4a3ccde134"
EXPECTED_LINKED_ELF_SHA256 = "788590c4fab137793a2cdd584ecda96ad9652a6c82200bbd20c4bc8d73e4c449"
CONFIG_PREFIX = "OPENMW_PS3_WP1022_CLOUD_PRODUCTION_ALPHA "
RESULT_PREFIX = "OPENMW_PS3_WP1022_CLOUD_PRODUCTION_ALPHA_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
RENDER_DEVICE_SOURCE = ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
SKY_SOURCE = ROOT / "platform/ps3/shader_pack/sources/sky.fcg"
PRIOR_WP1020 = (
    ROOT
    / "reports/runtime/wp1020-cloud-final-output-rpcs3-0002/cloud-final-output-verification.json"
)
REJECTED_V1 = ROOT / "reports/runtime/wp1022-cloud-production-alpha-rpcs3-0001"


def changed_indices(reference: bytes, image: bytes) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(reference), 3)
        if reference[offset : offset + 3] != image[offset : offset + 3]
    }


def channel_values(image: bytes) -> bytes:
    return image[::3]


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-production-alpha.txt",
        "pre_rgb": evidence_dir / "cloud-production-pre-rgb.ppm",
        "pre_alpha": evidence_dir / "cloud-production-pre-alpha.ppm",
        "zero_rgb": evidence_dir / "cloud-production-zero-rgb.ppm",
        "zero_alpha": evidence_dir / "cloud-production-zero-alpha.ppm",
        "post_rgb": evidence_dir / "cloud-production-post-rgb.ppm",
        "post_alpha": evidence_dir / "cloud-production-post-alpha.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    rejected_paths = {
        "pre_alpha": REJECTED_V1 / "cloud-production-pre-alpha.ppm",
        "post_alpha": REJECTED_V1 / "cloud-production-post-alpha.ppm",
        "marker": REJECTED_V1 / "cloud-production-alpha.txt",
    }
    for path in (
        *paths.values(),
        *rejected_paths.values(),
        RENDER_DEVICE_SOURCE,
        BACKEND_SOURCE,
        SKY_SOURCE,
        PRIOR_WP1020,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    prior = json.loads(PRIOR_WP1020.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(
        paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX
    )
    marker = records[0] if len(records) == 1 else {}
    native_draws = common.records(
        paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX
    )
    sentinels = set(stage.get("enabled_sentinels", []))

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for name in (
        "pre_rgb",
        "pre_alpha",
        "zero_rgb",
        "zero_alpha",
        "post_rgb",
        "post_alpha",
    ):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre_rgb"]
    rgb_mask = changed_indices(images["zero_rgb"], images["post_rgb"])
    alpha_mask = changed_indices(images["zero_alpha"], images["post_alpha"])
    rgb_delta = common.pixel_delta(
        images["zero_rgb"], images["post_rgb"], width, height
    )
    alpha_delta = common.pixel_delta(
        images["zero_alpha"], images["post_alpha"], width, height
    )
    pre_alpha_values = channel_values(images["pre_alpha"])
    zero_alpha_values = channel_values(images["zero_alpha"])
    post_alpha_values = channel_values(images["post_alpha"])
    post_alpha_on_rgb = [post_alpha_values[index] for index in rgb_mask]

    rejected_images: dict[str, bytes] = {}
    for name in ("pre_alpha", "post_alpha"):
        rejected_width, rejected_height, rejected_pixels = common.read_ppm(
            rejected_paths[name]
        )
        if (rejected_width, rejected_height) != (1280, 720):
            raise AssertionError("rejected WP1022 v1 dimensions drifted")
        rejected_images[name] = rejected_pixels

    expected_hash_keys = {
        "pre_rgb": "pre_rgb_hash",
        "pre_alpha": "pre_alpha_hash",
        "zero_rgb": "zero_rgb_hash",
        "zero_alpha": "zero_alpha_hash",
        "post_rgb": "post_rgb_hash",
        "post_alpha": "post_alpha_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1022"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_production_alpha_surface")
        == "a8r8g8b8_main_display_sentinel_only"
        and stage.get("production_default_surface") == "x8r8g8b8"
        and stage.get("cloud_production_alpha_zero_control") == "clear_a_only"
        and stage.get("diagnostic_behavior")
        == "release_disabled_production_framebuffer_alpha_capture"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1022-cloud-production-alpha.enabled" in sentinels
        and "wp1021-cloud-late-blend-reassert.enabled" not in sentinels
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
    checks["same_packet_production_shader_state"] = (
        common.integer(marker, "same_packet") == 1
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and common.integer(marker, "exact_geometry") == 1
        and marker.get("fragment_program") == "sky"
        and marker.get("texture_binding") == "source"
        and marker.get("blend") == "disabled"
        and marker.get("depth_enabled") == "1"
        and marker.get("depth_func") == "lequal"
        and marker.get("depth_write") == "disabled"
        and marker.get("cull") == "back"
        and marker.get("scissor") == "source"
    )
    checks["sentinel_only_a8_surface_contract"] = (
        marker.get("surface_format") == "a8r8g8b8_diagnostic_override"
        and marker.get("production_default_surface_format") == "x8r8g8b8"
        and marker.get("surface_override_scope") == "main_display_sentinel_only"
        and marker.get("color_mask") == "rgba"
        and marker.get("alpha_zero_control") == "clear_a_only"
        and marker.get("alpha_source") == "surface_most_significant_byte"
        and common.integer(marker, "alpha_shift") == 24
    )
    checks["six_readbacks_and_hashes_exact"] = (
        all(common.integer(marker, f"{name}_captured") == 1 for name in (
            "pre_rgb", "pre_alpha", "zero_rgb", "zero_alpha", "post_rgb", "post_alpha"
        ))
        and all(value == (1280, 720) for value in dimensions.values())
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["alpha_only_clear_preserves_rgb_exactly"] = (
        images["pre_rgb"] == images["zero_rgb"]
        and common.fnv1a64(images["pre_rgb"])
        == common.fnv1a64(images["zero_rgb"])
    )
    checks["alpha_zero_control_validates_a8_readback"] = (
        set(zero_alpha_values) == {0}
        and images["zero_alpha"] == bytes(len(images["zero_alpha"]))
    )
    checks["pre_alpha_plane_is_material"] = (
        min(pre_alpha_values) == 191
        and max(pre_alpha_values) == 255
        and len(set(pre_alpha_values)) == 65
    )
    checks["production_sky_writes_full_alpha_range"] = (
        min(post_alpha_values) == 0
        and max(post_alpha_values) == 255
        and len(set(post_alpha_values)) == 256
        and alpha_delta["changed_pixels"] == 384463
        and alpha_delta["difference_bounds"] == [0, 0, 1279, 305]
        and alpha_delta["maximum_channel_delta"] == 255
    )
    checks["production_rgb_draw_is_material"] = (
        rgb_delta["changed_pixels"] == 385785
        and rgb_delta["difference_bounds"] == [0, 0, 1279, 306]
        and rgb_delta["maximum_channel_delta"] == 39
    )
    checks["alpha_and_rgb_coverage_correspond"] = (
        alpha_mask < rgb_mask
        and len(alpha_mask) == 384463
        and len(rgb_mask - alpha_mask) == 1322
        and len(alpha_mask - rgb_mask) == 0
        and min(post_alpha_on_rgb) == 0
        and max(post_alpha_on_rgb) == 255
        and len(set(post_alpha_on_rgb)) == 256
        and post_alpha_on_rgb.count(0) == 1322
        and post_alpha_on_rgb.count(255) == 1040
    )
    render_source = RENDER_DEVICE_SOURCE.read_text(encoding="utf-8")
    rejected_pre = channel_values(rejected_images["pre_alpha"])
    rejected_post = channel_values(rejected_images["post_alpha"])
    checks["rejected_v1_is_fixed_x8_high_byte_not_alpha_evidence"] = (
        set(rejected_pre) == {255}
        and set(rejected_post) == {255}
        and rejected_pre == rejected_post
        and "GCM_SURFACE_X8R8G8B8" in render_source
        and "GCM_SURFACE_A8R8G8B8" in render_source
        and "wp1022MainDisplaySurface" in render_source
    )
    sky_source = SKY_SOURCE.read_text(encoding="utf-8")
    checks["compiled_source_contract_computes_alpha"] = (
        "sampled.a * passColor.a * opacity" in sky_source
        and "color = lerp(atmosphere, clouds, textureWeight);" in sky_source
        and prior.get("passed") is True
        and prior.get("coverage", {}).get("blended_changed_pixels") == 0
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("production_behavior_changed") is False
        and paths["frame"].stat().st_size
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

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1022",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "production_sky_writes_material_full_range_alpha",
        "evidence": str(evidence_dir),
        "alpha_zero_control": {
            "rgb_bit_identical": images["pre_rgb"] == images["zero_rgb"],
            "unique_alpha_values": sorted(set(zero_alpha_values)),
        },
        "pre_alpha": {
            "minimum": min(pre_alpha_values),
            "maximum": max(pre_alpha_values),
            "unique_values": len(set(pre_alpha_values)),
        },
        "production_rgb": rgb_delta,
        "production_alpha": alpha_delta,
        "coverage": {
            "rgb_pixels": len(rgb_mask),
            "alpha_pixels": len(alpha_mask),
            "intersection_pixels": len(rgb_mask & alpha_mask),
            "rgb_only_zero_alpha_pixels": len(rgb_mask - alpha_mask),
            "alpha_only_pixels": len(alpha_mask - rgb_mask),
            "alpha_is_strict_subset_of_rgb": alpha_mask < rgb_mask,
            "post_alpha_unique_values_on_rgb": len(set(post_alpha_on_rgb)),
            "post_alpha_minimum_on_rgb": min(post_alpha_on_rgb),
            "post_alpha_maximum_on_rgb": max(post_alpha_on_rgb),
            "post_alpha_zero_pixels_on_rgb": post_alpha_on_rgb.count(0),
            "post_alpha_255_pixels_on_rgb": post_alpha_on_rgb.count(255),
        },
        "rejected_v1": {
            "evidence": str(REJECTED_V1),
            "reason": "live production surface was X8R8G8B8, whose fixed high byte is not framebuffer alpha",
            "pre_unique_high_bytes": sorted(set(rejected_pre)),
            "post_unique_high_bytes": sorted(set(rejected_post)),
            "accepted_as_alpha_evidence": False,
        },
        "missing_or_constant_sky_alpha_hypothesis": False,
        "surface_format_is_causal_for_blend": "open_requires_a8_production_blend_ab",
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        **{
            f"{name}_ppm_sha256": common.sha256_file(paths[name])
            for name in images
        },
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "compare_exact_production_blend_on_sentinel_a8_surface_against_wp1020_x8_noop",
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
