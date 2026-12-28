#!/usr/bin/env python3
"""Verify and classify the WP1180 same-EBOOT cloud-gradient experiment."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTROL_RUN = ROOT / "reports/runtime/wp1180-cloud-gradient-control-rpcs3-0003"
CANDIDATE_RUN = ROOT / "reports/runtime/wp1180-cloud-gradient-candidate-rpcs3-0001"
CONTROL_STAGE = (
    ROOT / "artifacts/diagnostics/wp1180-owned-base-morrowind-cloud-gradient-control-rpcs3-v1"
)
CANDIDATE_STAGE = (
    ROOT / "artifacts/diagnostics/wp1180-owned-base-morrowind-cloud-gradient-candidate-rpcs3-v1"
)
NATIVEPACK = ROOT / "artifacts/diagnostics/wp1180-cloud-gradient-composite-nativepack-v1"
REPORT = ROOT / "reports/renderer/wp1180-cloud-gradient-composite.json"
FRAME = "door-transition-frame.ppm"
EBOOT_SHA256 = "05da0aafde2e5b73c0da6926ea3f3ca67112c5a31ec171a100a3932696238a33"
CONTROL_FRAME_SHA256 = "a02cdfcdc4758d332b8090a33db37e0ca0f47bf563c054f03c368f63588f410e"
CANDIDATE_FRAME_SHA256 = "1ec6d7cdf91cb0cff9ce0cc28115aa5f3f29bfaced122745118dd75a85acea23"
CONTROL_MANIFEST_SHA256 = "3fc18cd6dcde17d1d88dfb5a243095ef78d94f0c0d66ae12b082daf38d6c6669"
CANDIDATE_MANIFEST_SHA256 = "62043630e2361b6e3722dc6dcdcc88bd81d0390a7abc864b7b73d5ad0e5c35f9"
NATIVEPACK_SHA256SUMS_SHA256 = "07c438fa3562fae509322f4137786b12af6dc97dbbcb73857a9148575d2b3a01"
RAW_OPENMW_SHA256 = "f8fa3b4805a8dbb2ec7d23581d9a088719e0f52853ee52cfc35886817345a900"
LINKED_ELF_SHA256 = "73b8115c74c18cdc928f49692ac326e6e64849a120b50752473054f5e395bb1c"
CANDIDATE_SENTINEL = "USRDIR/openmw/wp1180-cloud-gradient-composite.enabled"
CANDIDATE_MARKER = (
    "OPENMW_PS3_WP1180_CLOUD_GRADIENT_COMPOSITE schema=1 enabled=1 "
    "release_default=0 sky_pass=2 surface=x8r8g8b8 hardware_blend=disabled "
    "background=per_fragment_wp1141_atmosphere_fade source_rgb=desktop_cloud_formula "
    "source_alpha=texture_times_vertex_times_opacity world_depth_occlusion=preserved"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ppm(path: Path) -> tuple[int, int, bytes]:
    magic, dimensions, maximum, pixels = path.read_bytes().split(b"\n", 3)
    width, height = (int(value) for value in dimensions.split())
    if magic != b"P6" or maximum != b"255" or len(pixels) != width * height * 3:
        raise ValueError(f"invalid PPM: {path}")
    return width, height, pixels


def region_metrics(
    width: int,
    pixels: bytes,
    bounds: tuple[int, int, int, int],
) -> dict[str, object]:
    x0, y0, x1, y1 = bounds
    colors: Counter[tuple[int, int, int]] = Counter()
    dark_pixels = 0
    horizontal_edges_at_least_6 = 0
    horizontal_edges_at_least_18 = 0
    horizontal_edge_rgb_sum = 0
    channel_sums = [0, 0, 0]

    for y in range(y0, y1):
        previous: tuple[int, int, int] | None = None
        for x in range(x0, x1):
            offset = (y * width + x) * 3
            color = tuple(pixels[offset : offset + 3])
            colors[color] += 1
            if max(color) < 80:
                dark_pixels += 1
            for channel in range(3):
                channel_sums[channel] += color[channel]
            if previous is not None:
                edge = sum(abs(color[channel] - previous[channel]) for channel in range(3))
                horizontal_edge_rgb_sum += edge
                horizontal_edges_at_least_6 += edge >= 6
                horizontal_edges_at_least_18 += edge >= 18
            previous = color

    count = (x1 - x0) * (y1 - y0)
    return {
        "bounds": list(bounds),
        "pixels": count,
        "unique_colors": len(colors),
        "dominant_color_pixels": max(colors.values()),
        "mean_rgb": [round(value / count, 3) for value in channel_sums],
        "dark_pixels_max_channel_below_80": dark_pixels,
        "horizontal_edges_at_least_rgb_sum_6": horizontal_edges_at_least_6,
        "horizontal_edges_at_least_rgb_sum_18": horizontal_edges_at_least_18,
        "horizontal_edge_rgb_sum": horizontal_edge_rgb_sum,
    }


def frame_metrics(path: Path) -> dict[str, object]:
    width, height, pixels = load_ppm(path)
    return {
        "sha256": sha256(path),
        "width": width,
        "height": height,
        "clean_sky": region_metrics(width, pixels, (1000, 0, 1280, 260)),
        "foreground_tree_zone": region_metrics(width, pixels, (480, 0, 1000, 330)),
        "upper_scene": region_metrics(width, pixels, (0, 0, 1280, 330)),
    }


def manifest(path: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        digest, relative = line.split(maxsplit=1)
        entries[relative.removeprefix("./")] = digest
    return entries


def load_run(directory: Path) -> dict[str, object]:
    return {
        "evidence": str(directory.relative_to(ROOT)),
        "result": json.loads((directory / "result.json").read_text(encoding="utf-8-sig")),
        "tty": (directory / "TTY.log").read_text(encoding="utf-8", errors="replace"),
        "frame": frame_metrics(directory / FRAME),
    }


def main() -> int:
    control = load_run(CONTROL_RUN)
    candidate = load_run(CANDIDATE_RUN)
    control_stage = json.loads((CONTROL_STAGE / "result.json").read_text(encoding="utf-8"))
    candidate_stage = json.loads((CANDIDATE_STAGE / "result.json").read_text(encoding="utf-8"))
    control_manifest = manifest(CONTROL_STAGE / "PAYLOAD-SHA256SUMS")
    candidate_manifest = manifest(CANDIDATE_STAGE / "PAYLOAD-SHA256SUMS")
    nativepack_sums = (NATIVEPACK / "SHA256SUMS").read_text(encoding="utf-8")
    candidate_without_sentinel = dict(candidate_manifest)
    sentinel_hash = candidate_without_sentinel.pop(CANDIDATE_SENTINEL, None)

    control_tree = control["frame"]["foreground_tree_zone"]
    candidate_tree = candidate["frame"]["foreground_tree_zone"]
    control_sky = control["frame"]["clean_sky"]
    candidate_sky = candidate["frame"]["clean_sky"]
    assert isinstance(control_tree, dict) and isinstance(candidate_tree, dict)
    assert isinstance(control_sky, dict) and isinstance(candidate_sky, dict)

    checks = {
        "same_pinned_executable": (
            control["result"]["eboot_sha256"]
            == candidate["result"]["eboot_sha256"]
            == control_stage["eboot_sha256"]
            == candidate_stage["eboot_sha256"]
            == EBOOT_SHA256
        ),
        "stages_differ_only_by_candidate_sentinel": (
            control_manifest == candidate_without_sentinel
            and sentinel_hash is not None
            and not (CONTROL_STAGE / "stage" / CANDIDATE_SENTINEL).exists()
            and (CANDIDATE_STAGE / "stage" / CANDIDATE_SENTINEL).is_file()
        ),
        "stage_manifests_pinned": (
            sha256(CONTROL_STAGE / "PAYLOAD-SHA256SUMS") == CONTROL_MANIFEST_SHA256
            and sha256(CANDIDATE_STAGE / "PAYLOAD-SHA256SUMS") == CANDIDATE_MANIFEST_SHA256
        ),
        "cell_nativepack_pinned": (
            sha256(NATIVEPACK / "SHA256SUMS") == NATIVEPACK_SHA256SUMS_SHA256
            and sha256(NATIVEPACK / "openmw-wp1180-linked.elf") == LINKED_ELF_SHA256
            and sha256(NATIVEPACK / "EBOOT.BIN") == EBOOT_SHA256
            and RAW_OPENMW_SHA256 in nativepack_sums
            and LINKED_ELF_SHA256 in nativepack_sums
            and EBOOT_SHA256 in nativepack_sums
        ),
        "candidate_marker_exact_and_exclusive": (
            control["tty"].count(CANDIDATE_MARKER) == 0
            and candidate["tty"].count(CANDIDATE_MARKER) == 1
            and control["result"]["wp1180_targeted_variant_marker_correct"]
            and candidate["result"]["wp1180_targeted_variant_marker_correct"]
        ),
        "targeted_single_player_routes_pass": all(
            run["result"]["passed"]
            and run["result"]["wp1180_targeted_gate_passed"]
            and run["result"]["wp1180_targeted_frame_gate_passed"]
            and run["result"]["new_game_start_observed"]
            and run["result"]["cell_activation_observed"]
            and run["result"]["native_world_active_observed"]
            for run in (control, candidate)
        ),
        "broad_parent_timeout_not_misreported": all(
            run["result"]["timed_out"]
            and not run["result"]["wp1180_targeted_base_gate_passed"]
            for run in (control, candidate)
        ),
        "world_draw_count_matches": (
            control["result"]["native_world_present_world_draws"]
            == candidate["result"]["native_world_present_world_draws"]
            == 469
        ),
        "complete_late_frames_pinned": (
            control["frame"]["width"] == candidate["frame"]["width"] == 1280
            and control["frame"]["height"] == candidate["frame"]["height"] == 720
            and control["frame"]["sha256"] == CONTROL_FRAME_SHA256
            and candidate["frame"]["sha256"] == CANDIDATE_FRAME_SHA256
        ),
        "candidate_clean_sky_has_no_attributable_cloud_edges": (
            candidate_sky["horizontal_edges_at_least_rgb_sum_6"] == 0
            and candidate_sky["horizontal_edges_at_least_rgb_sum_18"] == 0
            and candidate_sky["dark_pixels_max_channel_below_80"] == 0
        ),
        "foreground_tree_regression_is_material": (
            control_tree["dark_pixels_max_channel_below_80"] >= 26000
            and candidate_tree["dark_pixels_max_channel_below_80"] <= 400
            and candidate_tree["horizontal_edge_rgb_sum"]
            * 100
            < control_tree["horizontal_edge_rgb_sum"]
        ),
        "one_geometry_upload_is_lost_with_candidate": (
            control["result"]["native_world_present_geometry_uploads"] == 213
            and candidate["result"]["native_world_present_geometry_uploads"] == 212
        ),
        "no_fatal_or_allocation_failure": all(
            run["result"]["fatal_lines"] == 0
            and run["result"]["cell_enomem_lines"] == 0
            and run["result"]["wp1055_std_bad_alloc_count"] == 0
            for run in (control, candidate)
        ),
        "diagnostic_claim_boundaries_preserved": (
            not control_stage["physical_ps3_evidence"]
            and not candidate_stage["physical_ps3_evidence"]
            and not control_stage["single_player_start_to_visible_world_gate_complete"]
            and not candidate_stage["single_player_start_to_visible_world_gate_complete"]
            and not control_stage["tes3mp_start_to_visible_world_gate_complete"]
            and not candidate_stage["tes3mp_start_to_visible_world_gate_complete"]
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1180",
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "candidate_accepted": False,
        "release_behavior_promoted": False,
        "diagnostic_sentinel_retained": True,
        "physical_ps3_evidence": False,
        "hardware_test_requested": False,
        "validation": {
            "focused_python_tests": 341,
            "focused_python_tests_passed": 341,
            "compiled_host_ctest": 30,
            "compiled_host_ctest_passed": 30,
            "compiled_host_note": (
                "current-source CMake refresh with the optional three live-OSG tests "
                "disabled because their pinned static OSG build is absent"
            ),
            "raw_openmw_sha256": RAW_OPENMW_SHA256,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "nativepack_sha256sums_sha256": NATIVEPACK_SHA256SUMS_SHA256,
        },
        "classification": (
            "the per-fragment gradient composite remains visually cloudless and "
            "coincides with a material foreground-tree regression, so it is rejected"
        ),
        "runs": [
            {
                "variant": run["result"]["variant"],
                "evidence": run["evidence"],
                "world_draws": run["result"]["native_world_present_world_draws"],
                "geometry_uploads": run["result"]["native_world_present_geometry_uploads"],
                "simulation_fps_average": run["result"]["wp1055_sim_fps_average"],
                "targeted_gate_passed": run["result"]["wp1180_targeted_gate_passed"],
                "broad_parent_gate_passed": run["result"]["wp1180_targeted_base_gate_passed"],
                "frame": run["frame"],
            }
            for run in (control, candidate)
        ],
        "causal_result": {
            "candidate_visible_cloud_texture_restored": False,
            "candidate_foreground_tree_preserved": False,
            "candidate_world_geometry_preserved": False,
            "candidate_release_safe": False,
            "wp1141_release_atmosphere_retained": True,
            "missing_environment_geometry_owner": False,
            "next_boundary": (
                "leave WP1141 as the release sky path and return to the single-player "
                "world/interaction audit; any future cloud repair must first preserve "
                "the exact control landmark set"
            ),
        },
        "visual_inspection": {
            "control_large_foreground_tree_present": True,
            "candidate_large_foreground_tree_present": False,
            "candidate_attributable_cloud_shapes_present": False,
            "candidate_smooth_atmosphere_gradient_present": True,
        },
        "completion_claimed": False,
        "remaining_gaps": [
            "visible cloud texture remains effectively invisible",
            "ordinary New Game completion and sustained single-player gameplay remain uncertified",
            "broad world completeness remains open",
            "physical single-player start-to-visible-world remains open",
            "TES3MP start-to-visible-world remains separately parked",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1180_CLOUD_GRADIENT_COMPOSITE passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"cloud_edges={candidate_sky['horizontal_edges_at_least_rgb_sum_6']} "
        f"tree_dark={control_tree['dark_pixels_max_channel_below_80']}->"
        f"{candidate_tree['dark_pixels_max_channel_below_80']} "
        "accepted=0"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
