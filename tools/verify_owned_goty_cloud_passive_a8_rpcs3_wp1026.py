#!/usr/bin/env python3
"""Verify WP1026 passive ordinary A8 cloud capture evidence."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "3743bde96c11ef7d7276c1eeae724b8c14aa601be80c6935f45f8c8814d6e4b1"
EXPECTED_LINKED_ELF_SHA256 = "bb14a9bbcedf435e5306bd9239001898245a69d5fae1b91b7d919f9045583c08"
CONFIG_PREFIX = "OPENMW_PS3_WP1026_CLOUD_PASSIVE_A8 "
RESULT_PREFIX = "OPENMW_PS3_WP1026_CLOUD_PASSIVE_A8_RESULT "
A8_RESULT_PREFIX = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT "
NATIVE_DRAW_PREFIX = "OPENMW_PS3_WP1000_SKY_DRAW "
BACKEND_SOURCE = ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
WP1025_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
)
WP1025_A8_FRAME = (
    ROOT
    / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/guest-door-transition-frame.ppm"
)


def changed_deltas(reference: bytes, image: bytes) -> collections.Counter:
    result: collections.Counter = collections.Counter()
    for offset in range(0, len(reference), 3):
        if reference[offset : offset + 3] != image[offset : offset + 3]:
            result[
                tuple(
                    int(image[offset + channel]) - int(reference[offset + channel])
                    for channel in range(3)
                )
            ] += 1
    return result


def pixel_indices(pixels: bytes, predicate) -> set[int]:
    return {
        offset // 3
        for offset in range(0, len(pixels), 3)
        if predicate(pixels[offset : offset + 3])
    }


def bounds(indices: set[int], width: int) -> list[int] | None:
    if not indices:
        return None
    return [
        min(index % width for index in indices),
        min(index // width for index in indices),
        max(index % width for index in indices),
        max(index // width for index in indices),
    ]


def verify(evidence_dir: Path, stage_result_path: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_result_path.resolve(strict=True)
    paths = {
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-door-transition-frame.ppm",
        "marker": evidence_dir / "cloud-passive-a8.txt",
        "a8_marker": evidence_dir / "main-display-a8.txt",
        "pre": evidence_dir / "cloud-passive-a8-pre.ppm",
        "post": evidence_dir / "cloud-passive-a8-post.ppm",
        "native": evidence_dir / "sky-native-submission.txt",
        "cloud_contract": evidence_dir / "cloud-contract.txt",
    }
    for path in (
        *paths.values(),
        stage_result_path,
        BACKEND_SOURCE,
        WP1025_VERIFICATION,
        WP1025_A8_FRAME,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8-sig"))
    base = json.loads(paths["result"].read_text(encoding="utf-8-sig"))
    wp1025 = json.loads(WP1025_VERIFICATION.read_text(encoding="utf-8"))
    tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
    configs = common.records(tty, CONFIG_PREFIX)
    records = common.records(paths["marker"].read_text(encoding="utf-8"), RESULT_PREFIX)
    marker = records[0] if len(records) == 1 else {}
    a8_records = common.records(
        paths["a8_marker"].read_text(encoding="utf-8"), A8_RESULT_PREFIX
    )
    a8_marker = a8_records[0] if len(a8_records) == 1 else {}
    native_draws = common.records(
        paths["native"].read_text(encoding="utf-8"), NATIVE_DRAW_PREFIX
    )
    sentinels = set(stage.get("enabled_sentinels", []))

    images: dict[str, bytes] = {}
    dimensions: dict[str, tuple[int, int]] = {}
    for name in ("pre", "post", "frame"):
        width, height, pixels = common.read_ppm(paths[name])
        dimensions[name] = (width, height)
        images[name] = pixels
    _, _, wp1025_a8_frame = common.read_ppm(WP1025_A8_FRAME)
    width, height = dimensions["pre"]
    pre_post_delta = common.pixel_delta(images["pre"], images["post"], width, height)
    post_final_delta = common.pixel_delta(images["post"], images["frame"], width, height)
    prior_final_delta = common.pixel_delta(
        wp1025_a8_frame, images["frame"], width, height
    )
    pre_post_palette = changed_deltas(images["pre"], images["post"])
    anomaly_sets = {
        name: {
            "saturated": pixel_indices(
                pixels, lambda rgb: max(rgb) == 255 and min(rgb) == 0
            ),
            "high_chroma": pixel_indices(
                pixels, lambda rgb: max(rgb) - min(rgb) >= 192
            ),
        }
        for name, pixels in images.items()
    }

    checks: dict[str, bool] = {}
    checks["stage_contract"] = (
        stage.get("work_package") == "WP-1026"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("linked_elf_sha256") == EXPECTED_LINKED_ELF_SHA256
        and stage.get("main_display_surface_format") == "a8r8g8b8"
        and stage.get("main_display_a8_candidate_enabled") is True
        and stage.get("cloud_passive_a8_ordinary_production_draw") is True
        and stage.get("cloud_passive_a8_duplicate_draw") is False
        and stage.get("cloud_passive_a8_render_state_changed") is False
        and stage.get("diagnostic_draw_or_shader_sentinel_present") is False
        and stage.get("diagnostic_behavior")
        == "release_disabled_passive_pre_post_readback"
        and stage.get("production_behavior_changed") is False
        and stage.get("physical_hardware_target") is False
        and "wp1025-main-display-a8.enabled" in sentinels
        and "wp1026-cloud-passive-a8.enabled" in sentinels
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
    checks["ordinary_draw_contract_is_passive"] = (
        common.integer(marker, "ordinary_production_draw") == 1
        and common.integer(marker, "render_state_changed") == 0
        and common.integer(marker, "duplicate_draw") == 0
        and common.integer(marker, "geometry") > 0
        and common.integer(marker, "texture") > 0
        and common.integer(marker, "vertices") == 65
        and common.integer(marker, "indices") == 336
        and marker.get("fragment_program") == "sky"
        and marker.get("texture_binding") == "source"
        and marker.get("blend") == "source_alpha_one_minus_source_alpha"
        and marker.get("surface_format") == "a8r8g8b8"
    )
    checks["a8_surface_marker_is_exact"] = (
        len(a8_records) == 1
        and a8_marker.get("surface_scope") == "main_display_only"
        and a8_marker.get("surface_format") == "a8r8g8b8"
        and common.integer(a8_marker, "ordinary_submission") == 1
        and common.integer(a8_marker, "diagnostic_draw") == 0
        and common.integer(a8_marker, "diagnostic_clear") == 0
        and common.integer(a8_marker, "submission_readback") == 0
    )
    checks["captures_and_hashes_exact"] = (
        common.integer(marker, "pre_captured") == 1
        and common.integer(marker, "post_captured") == 1
        and all(value == (1280, 720) for value in dimensions.values())
        and int(marker.get("pre_hash", "0"), 16) == common.fnv1a64(images["pre"])
        and int(marker.get("post_hash", "0"), 16) == common.fnv1a64(images["post"])
    )
    checks["ordinary_cloud_draw_returns_to_one_level_only"] = (
        pre_post_delta["changed_pixels"] == 5344
        and pre_post_delta["difference_bounds"] == [0, 0, 1279, 46]
        and pre_post_delta["maximum_channel_delta"] == 1
        and pre_post_palette == collections.Counter({(0, -1, -1): 5344})
    )
    checks["passive_run_contains_no_high_chroma_anomaly"] = all(
        not anomaly_sets[name]["saturated"]
        and not anomaly_sets[name]["high_chroma"]
        for name in ("pre", "post", "frame")
    )
    checks["wp1025_corruption_is_not_reproduced"] = (
        wp1025.get("passed") is True
        and wp1025.get("corruption", {}).get("a8_high_chroma_pixels") == 22291
        and wp1025.get("corruption", {}).get("a8_saturated_primary_pixels") == 2255
        and prior_final_delta["changed_pixels"] == 898428
        and prior_final_delta["difference_bounds"] == [0, 0, 1279, 719]
    )
    checks["readback_contains_transfer_and_finish_barriers"] = (
        "rsxSetTransferImage(context" in BACKEND_SOURCE.read_text(encoding="utf-8")
        and "rsxFinish(context, finishReference++)" in BACKEND_SOURCE.read_text(encoding="utf-8")
        and (WP1025_A8_FRAME.stat().st_size == paths["frame"].stat().st_size)
    )
    checks["ordinary_sky_reaches_native_backend"] = (
        len(native_draws) == 2
        and [common.integer(record, "sky_pass") for record in native_draws] == [0, 2]
        and all(common.integer(record, "submitted") == 1 for record in native_draws)
    )
    checks["valid_tty_and_no_fatal"] = not any(
        fatal.casefold() in tty.casefold()
        for fatal in (
            "OPENMW_PS3_FATAL",
            "Segmentation fault",
            "Unhandled exception",
            "std::bad_alloc",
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
        "work_package": "WP-1026",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "passive_readback_run_suppresses_wp1025_corruption_localization_perturbed",
        "evidence": str(evidence_dir),
        "pre_to_post": pre_post_delta,
        "pre_to_post_delta_palette": {
            ",".join(map(str, key)): value for key, value in pre_post_palette.items()
        },
        "post_to_final": post_final_delta,
        "wp1025_a8_final_to_wp1026_final": prior_final_delta,
        "anomalies": {
            name: {
                "saturated_primary_pixels": len(values["saturated"]),
                "saturated_primary_bounds": bounds(values["saturated"], width),
                "high_chroma_pixels": len(values["high_chroma"]),
                "high_chroma_bounds": bounds(values["high_chroma"], width),
            }
            for name, values in anomaly_sets.items()
        },
        "wp1025_corruption_reproduced": False,
        "ordinary_cloud_draw_localized_as_corruption_source": False,
        "passive_readback_is_observationally_neutral": False,
        "elapsed_seconds": base.get("elapsed_seconds"),
        "frame_sha256": common.sha256_file(paths["frame"]),
        "tty_sha256": common.sha256_file(paths["tty"]),
        "marker_sha256": common.sha256_file(paths["marker"]),
        "pre_ppm_sha256": common.sha256_file(paths["pre"]),
        "post_ppm_sha256": common.sha256_file(paths["post"]),
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
        "next_test": "ordinary_a8_finish_only_before_cloud_draw_without_transfer_or_readback",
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
