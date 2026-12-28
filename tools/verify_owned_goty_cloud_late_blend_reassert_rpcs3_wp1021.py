#!/usr/bin/env python3
"""Verify WP1021 late production cloud blend-enable reassertion evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "6422e5e394e55f386320130b0ce47abac4dfe4b5492232fe8d90718ed40bd6ca"
EXPECTED_LINKED_ELF_SHA256 = "dc73c2998c9e444746306a676dc9e22e62b3e3d26c381e090d9bb8768f05b0a1"
CONFIG_PREFIX = "OPENMW_PS3_WP1021_CLOUD_LATE_BLEND_REASSERT "
RESULT_PREFIX = "OPENMW_PS3_WP1021_CLOUD_LATE_BLEND_REASSERT_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
PRIOR_WP1020 = (
    ROOT
    / "reports/runtime/wp1020-cloud-final-output-rpcs3-0002/cloud-final-output-verification.json"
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


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-late-blend-reassert.txt",
        "pre": evidence_dir / "cloud-late-blend-pre.ppm",
        "control": evidence_dir / "cloud-late-blend-control.ppm",
        "variant": evidence_dir / "cloud-late-blend-reasserted.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    for path in (*paths.values(), BACKEND_SOURCE, PRIOR_WP1020):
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
    for name in ("pre", "control", "variant"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    width, height = dimensions["pre"]
    control_mask = changed_indices(images["pre"], images["control"])
    reassert_mask = changed_indices(images["control"], images["variant"])
    total_mask = changed_indices(images["pre"], images["variant"])
    control_delta = common.pixel_delta(
        images["pre"], images["control"], width, height
    )
    reassert_delta = common.pixel_delta(
        images["control"], images["variant"], width, height
    )
    total_delta = common.pixel_delta(
        images["pre"], images["variant"], width, height
    )
    control_deltas = changed_deltas(images["pre"], images["control"])
    reassert_deltas = changed_deltas(images["control"], images["variant"])

    expected_hash_keys = {
        "pre": "pre_hash",
        "control": "control_hash",
        "variant": "reasserted_hash",
    }
    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1021"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("cloud_late_blend_expected_pass") == 2
        and stage.get("cloud_late_blend_same_packet") is True
        and stage.get("cloud_late_blend_changed_render_state")
        == "blend_enable_only"
        and stage.get("diagnostic_behavior")
        == "release_disabled_same_submit_late_blend_enable_ab"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1021-cloud-late-blend-reassert.enabled" in sentinels
        and "wp1020-cloud-final-output.enabled" not in sentinels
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
    checks["same_packet_blend_enable_only"] = (
        common.integer(marker, "same_packet") == 1
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and common.integer(marker, "exact_geometry") == 1
        and marker.get("control_blend_enable_order")
        == "before_fragment_and_texture"
        and marker.get("variant_blend_enable_order")
        == "after_fragment_and_texture"
        and marker.get("changed_render_state_commands") == "blend_enable_only"
    )
    checks["all_other_production_state_is_exact"] = (
        marker.get("blend_equation") == "add"
        and marker.get("blend_function") == "src_alpha_one_minus_src_alpha"
        and marker.get("depth_enabled") == "1"
        and marker.get("depth_func") == "lequal"
        and marker.get("depth_write") == "disabled"
        and marker.get("cull") == "back"
        and marker.get("scissor") == "source"
        and marker.get("fragment_program") == "sky"
        and marker.get("texture_binding") == "source"
    )
    checks["three_readbacks_and_hashes_exact"] = (
        common.integer(marker, "pre_captured") == 1
        and common.integer(marker, "control_captured") == 1
        and common.integer(marker, "reasserted_captured") == 1
        and all(dimensions[name] == (1280, 720) for name in dimensions)
        and all(
            int(marker.get(hash_key, "0"), 16) == common.fnv1a64(images[name])
            for name, hash_key in expected_hash_keys.items()
        )
    )
    checks["control_is_one_level_cloud_accumulation"] = (
        control_delta["changed_pixels"] == 51587
        and control_delta["difference_bounds"] == [0, 0, 1279, 53]
        and control_delta["maximum_channel_delta"] == 1
        and set(control_deltas).issubset({(-1, -1, -1), (0, -1, -1), (0, 0, -1)})
    )
    checks["late_reassert_is_one_more_level_only"] = (
        reassert_delta["changed_pixels"] == 50995
        and reassert_delta["difference_bounds"] == [0, 0, 1279, 53]
        and reassert_delta["maximum_channel_delta"] == 1
        and set(reassert_deltas).issubset({(-1, -1, -1), (0, -1, -1), (0, 0, -1)})
    )
    checks["late_reassert_adds_no_coverage"] = (
        reassert_mask < control_mask
        and control_mask == total_mask
        and len(control_mask & reassert_mask) == 50995
    )
    checks["cumulative_result_is_two_level_only"] = (
        total_delta["changed_pixels"] == 51587
        and total_delta["difference_bounds"] == [0, 0, 1279, 53]
        and total_delta["maximum_channel_delta"] == 2
    )
    checks["wp1020_exact_noop_motivation_is_retained"] = (
        prior.get("passed") is True
        and prior.get("coverage", {}).get("blended_changed_pixels") == 0
        and prior.get("cpu_reference", {}).get("predicted_changed_pixels") == 236523
        and prior.get("physical_ps3_evidence") is False
    )
    checks["cloud_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws]
        == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
    )
    backend = BACKEND_SOURCE.read_text(encoding="utf-8")
    checks["release_disabled_exact_command_boundary"] = (
        "wp1021-cloud-late-blend-reassert.enabled" in backend
        and "changed_render_state_commands=blend_enable_only" in backend
        and "This is the only render-state command changed by the variant" in backend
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
        "work_package": "WP-1021",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "late_blend_enable_reassert_adds_only_duplicate_one_level_accumulation",
        "evidence": str(evidence_dir),
        "control_from_pre": control_delta,
        "reasserted_from_control": reassert_delta,
        "reasserted_from_pre": total_delta,
        "set_relationships": {
            "control_pixels": len(control_mask),
            "reasserted_delta_pixels": len(reassert_mask),
            "total_pixels": len(total_mask),
            "reasserted_is_strict_subset_of_control": reassert_mask < control_mask,
            "total_equals_control": total_mask == control_mask,
        },
        "control_delta_palette": {
            ",".join(map(str, key)): value for key, value in control_deltas.items()
        },
        "reasserted_delta_palette": {
            ",".join(map(str, key)): value for key, value in reassert_deltas.items()
        },
        "late_blend_enable_is_production_repair": False,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "pre_ppm_sha256": common.sha256_file(paths["pre"]),
        "control_ppm_sha256": common.sha256_file(paths["control"]),
        "reasserted_ppm_sha256": common.sha256_file(paths["variant"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "capture_actual_sky_fpo_framebuffer_alpha_with_blending_disabled",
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
