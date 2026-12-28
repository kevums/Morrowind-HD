#!/usr/bin/env python3
"""Verify a matched desktop OpenMW marsh reference against the WP1121 PS3 frame."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

from PIL import Image

try:
    from inspect_esm3_exterior_refs import inspect_exterior
except ModuleNotFoundError:
    from tools.inspect_esm3_exterior_refs import inspect_exterior


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
DEFAULT_DESKTOP_ROOT = WORKSPACE / ".cache/wp1124-desktop-marsh-reference-0005"
DEFAULT_TRACE_ANALYSIS = (
    ROOT / "artifacts/diagnostics/wp1124-desktop-marsh-trace-analysis/trace-inspection.json"
)
DEFAULT_PS3_ROOT = ROOT / "reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001"
DEFAULT_ESM = WORKSPACE / "Morrowind/Data Files/Morrowind.esm"
DESKTOP_TRACE_SHA256 = "ac2f8b88db2ff4db6abec7baadf2a244855fa09a45e0bd9bc79b089fb387cc21"
DESKTOP_SNAPSHOT_SHA256 = "1a0fc11a8df15481b30e28d4ea910950be5ab54bef0ad16c8b850b531262cca7"
TRACE_ANALYSIS_SHA256 = "8d68feaedccba060769db690fed8ecae77cc0639060a95a9705c63efeeb7610a"
PS3_PANORAMA_SHA256 = "729388b303ea1ad2a77101b1b57a4e86d50438db4e41a4a353a51a81d05dc3f8"
PLAYER = (-9260.380859, -72831.789062, 92.262573)
PS3_YAW = -2.910292
VIEW_DISTANCE = 2048.0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_summary(path: Path) -> dict[str, object]:
    image = Image.open(path).convert("RGB")
    width, height = image.size
    pixels = list(image.get_flattened_data())
    top_pixels = list(image.crop((400, 0, 1100, 280)).get_flattened_data())
    top_counts = Counter(top_pixels)
    top_means = [
        sum(pixel[channel] for pixel in top_pixels) / len(top_pixels)
        for channel in range(3)
    ]
    top_std = [
        math.sqrt(
            sum((pixel[channel] - top_means[channel]) ** 2 for pixel in top_pixels)
            / len(top_pixels)
        )
        for channel in range(3)
    ]
    pale_by_row = []
    pale_pixels = 0
    dark_world_pixels = 0
    bottom_quarter_dark_world_pixels = 0
    for y in range(height):
        row = pixels[y * width : (y + 1) * width]
        row_pale = 0
        for red, green, blue in row:
            if red >= 220 and green >= 210 and blue >= 190:
                row_pale += 1
            if red <= 120 and green <= 120 and blue <= 120:
                dark_world_pixels += 1
                if y >= height * 3 // 4:
                    bottom_quarter_dark_world_pixels += 1
        pale_pixels += row_pale
        if row_pale >= 100:
            pale_by_row.append(y)
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "width": width,
        "height": height,
        "top_sky_unique_colors": len(top_counts),
        "top_sky_channel_std": [
            round(value, 6) for value in top_std
        ],
        "top_sky_dominant_fraction": round(
            max(top_counts.values()) / len(top_pixels), 9
        ),
        "pale_pixels": pale_pixels,
        "pale_first_row": pale_by_row[0] if pale_by_row else None,
        "pale_last_row": pale_by_row[-1] if pale_by_row else None,
        "dark_world_pixels": dark_world_pixels,
        "bottom_quarter_dark_world_pixels": bottom_quarter_dark_world_pixels,
    }


def angle_delta(bearing: float, yaw: float) -> float:
    value = bearing - yaw
    while value > math.pi:
        value -= 2.0 * math.pi
    while value < -math.pi:
        value += 2.0 * math.pi
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop-root", type=Path, default=DEFAULT_DESKTOP_ROOT)
    parser.add_argument("--trace-analysis", type=Path, default=DEFAULT_TRACE_ANALYSIS)
    parser.add_argument("--ps3-root", type=Path, default=DEFAULT_PS3_ROOT)
    parser.add_argument("--esm", type=Path, default=DEFAULT_ESM)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports/renderer/wp1124-desktop-marsh-reference.json",
    )
    args = parser.parse_args()

    desktop_root = args.desktop_root.resolve(strict=True)
    trace_path = (desktop_root / "marsh_reference.trace").resolve(strict=True)
    snapshot_path = (desktop_root / "settled-0013945360.png").resolve(strict=True)
    openmw_log_path = (
        desktop_root / "marsh_reference-user-data/config/openmw.log"
    ).resolve(strict=True)
    replay_path = (desktop_root / "marsh_reference-replay.txt").resolve(strict=True)
    trace_analysis_path = args.trace_analysis.resolve(strict=True)
    ps3_root = args.ps3_root.resolve(strict=True)
    ps3_snapshot_path = (
        ps3_root / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    ).resolve(strict=True)
    ps3_result_path = (ps3_root / "result.json").resolve(strict=True)
    esm_path = args.esm.resolve(strict=True)
    fixture_script_path = ROOT / "tests/renderer/fixtures/wp1124-marsh-reference.omwscripts"
    fixture_settings_path = ROOT / "tests/renderer/fixtures/wp1124-marsh-reference/settings.cfg"
    scene_source_path = Path(
        r"\\wsl.localhost\Ubuntu-24.04\home\kevums\.cache\openmw-ps3\wp410-configure-through-icu-v2\source\apps\openmw\mwworld\scene.cpp"
    )

    openmw_log = openmw_log_path.read_text(encoding="utf-8", errors="replace")
    replay = replay_path.read_text(encoding="utf-8", errors="replace")
    trace_analysis = json.loads(trace_analysis_path.read_text(encoding="utf-8"))
    trace_scene = trace_analysis["scenes"][0]
    runtime_lock = json.loads(
        (ROOT / "config/desktop-trace-lock.json").read_text(encoding="utf-8")
    )
    ps3_result = json.loads(ps3_result_path.read_text(encoding="utf-8"))
    fixture_script = fixture_script_path.read_text(encoding="utf-8")
    fixture_settings = fixture_settings_path.read_text(encoding="utf-8")
    scene_source = scene_source_path.read_text(encoding="utf-8")
    desktop_image = image_summary(snapshot_path)
    ps3_image = image_summary(ps3_snapshot_path)

    exterior = inspect_exterior(esm_path, (-2, -9), 1)
    expected_fern: dict[str, object] | None = None
    for cell in exterior["cells"].values():
        for reference in cell.get("references", []):
            if reference.get("id") != "flora_bc_fern_01":
                continue
            x, y, _z = reference["position"]
            dx = float(x) - PLAYER[0]
            dy = float(y) - PLAYER[1]
            distance = math.hypot(dx, dy)
            delta = angle_delta(math.atan2(dx, dy), PS3_YAW)
            if distance <= VIEW_DISTANCE and abs(delta) <= 0.75:
                expected_fern = {
                    "id": reference["id"],
                    "record_type": reference.get("record_type"),
                    "model": reference.get("model"),
                    "cell": next(
                        key
                        for key, value in exterior["cells"].items()
                        if reference in value.get("references", [])
                    ),
                    "position": reference["position"],
                    "distance": round(distance, 6),
                    "view_angle_delta_degrees": round(math.degrees(delta), 6),
                }
                break
        if expected_fern is not None:
            break

    tty = (ps3_root / "TTY.log").read_text(encoding="utf-8", errors="replace")
    activation_pattern = re.compile(
        r"^OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE schema=1 event=activate "
        r"id=(?P<id>.*?) distance=(?P<distance>[0-9.]+) .*?"
        r"visible_scenery=(?P<visible>[01]) populated_exterior=1$",
        re.MULTILINE,
    )
    activations = list(activation_pattern.finditer(tty))
    near_activations = [
        match for match in activations if float(match.group("distance")) <= VIEW_DISTANCE
    ]
    far_activations = [
        match for match in activations if float(match.group("distance")) > VIEW_DISTANCE
    ]
    nonvisible_activations = [
        match for match in activations if match.group("visible") == "0"
    ]
    fern_activations = [
        match for match in activations if match.group("id") == "flora_bc_fern_01"
    ]

    checks = {
        "locked_desktop_runtime": (
            "OpenMW version 0.51.0" in openmw_log
            and "Revision: f4bec41444" in openmw_log
            and runtime_lock["openmw"]["version"] == "0.51.0"
            and runtime_lock["openmw"]["revision"] == "f4bec41444"
            and runtime_lock["apitrace"]["version"] == "14.0"
        ),
        "base_morrowind_only": (
            "Loading content file Morrowind.esm" in openmw_log
            and "Loading content file Tribunal.esm" not in openmw_log
            and "Loading content file Bloodmoon.esm" not in openmw_log
        ),
        "matched_ps3_floor_settings": all(
            value in fixture_settings
            for value in (
                "resolution x = 1280",
                "resolution y = 720",
                "viewing distance = 2048",
                "distant terrain = false",
                "object paging = false",
                "enable shadows = false",
            )
        ),
        "matched_camera_fixture": all(
            value in fixture_script
            for value in (
                "-9260.380859 -72831.789062 92.262573",
                "-166.747",
                '"Seyda Neen"',
            )
        ),
        "cloudy_weather_and_hidden_gui": (
            'changeweather "Bitter Coast Region" 1' in fixture_script
            and "togglemenus" in fixture_script
        ),
        "trace_and_replay_locked": (
            sha256_file(trace_path) == DESKTOP_TRACE_SHA256
            and "Rendered 8817 frames" in replay
            and trace_scene.get("frames") == 8817
            and trace_scene.get("draws") == 542137
        ),
        "trace_analysis_locked": (
            sha256_file(trace_analysis_path) == TRACE_ANALYSIS_SHA256
            and len(trace_scene.get("shader_sources", [])) == 23
            and len(trace_scene.get("program_permutations", [])) == 13
        ),
        "desktop_snapshot_locked": (
            desktop_image["sha256"] == DESKTOP_SNAPSHOT_SHA256
            and (desktop_image["width"], desktop_image["height"]) == (1280, 720)
        ),
        "ps3_reference_locked": (
            ps3_image["sha256"] == PS3_PANORAMA_SHA256
            and (ps3_image["width"], ps3_image["height"]) == (1280, 720)
            and ps3_result.get("wp1121_wide_exterior_view_gate_passed") is True
        ),
        "fog_colored_horizon_is_desktop_reference_behavior": (
            desktop_image["pale_pixels"] >= 100_000
            and desktop_image["pale_first_row"] is not None
            and ps3_image["pale_pixels"] >= 100_000
        ),
        "desktop_cloud_sky_differs_from_flat_ps3_atmosphere": (
            desktop_image["top_sky_unique_colors"] >= 1_000
            and min(desktop_image["top_sky_channel_std"]) >= 8.0
            and ps3_image["top_sky_unique_colors"] <= 4
            and max(ps3_image["top_sky_channel_std"]) <= 1.0
        ),
        "ps3_near_world_is_not_wholly_blank": (
            ps3_image["dark_world_pixels"] >= 350_000
            and ps3_image["bottom_quarter_dark_world_pixels"] >= 200_000
        ),
        "owned_near_harvestable_fern_expected": (
            expected_fern is not None
            and expected_fern["record_type"] == "CONT"
            and expected_fern["distance"] <= VIEW_DISTANCE
        ),
        "near_mixed_detail_residency_starvation_observed": (
            len(activations) == 192
            and len(near_activations) == 53
            and len(far_activations) == 139
            and len(nonvisible_activations) == 0
            and len(fern_activations) == 0
            and "if (left.visibleScenery != right.visibleScenery)" in scene_source
            and "return left.visibleScenery;" in scene_source
            and "residents < stationaryResidentTarget" in scene_source
        ),
        "claims_remain_open": (
            ps3_result.get("physical_ps3_evidence") is False
            and ps3_result.get("wp1061_gate_passed") is False
        ),
    }

    report = {
        "schema_version": 1,
        "work_package": "WP-1124",
        "passed": all(checks.values()),
        "classification": "desktop_confirms_fog_backdrop_and_exposes_near_mixed_detail_priority_gap",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "desktop": {
            "runtime_version": "0.51.0",
            "runtime_revision": "f4bec41444",
            "trace_sha256": DESKTOP_TRACE_SHA256,
            "trace_bytes": trace_path.stat().st_size,
            "trace_frames": trace_scene["frames"],
            "trace_draws": trace_scene["draws"],
            "trace_median_draws_per_frame": trace_scene["draws_per_frame"]["median"],
            "trace_shader_sources": len(trace_scene["shader_sources"]),
            "trace_program_permutations": len(trace_scene["program_permutations"]),
            "snapshot_call": 13945360,
            "image": desktop_image,
        },
        "ps3": {
            "accepted_evidence": str(ps3_root.relative_to(ROOT)).replace("\\", "/"),
            "image": ps3_image,
            "activation_count": len(activations),
            "near_activation_count": len(near_activations),
            "far_activation_count": len(far_activations),
            "non_visible_scenery_activation_count": len(nonvisible_activations),
            "flora_bc_fern_01_activation_count": len(fern_activations),
        },
        "matched_reference": {
            "player_position": list(PLAYER),
            "ps3_yaw_radians": PS3_YAW,
            "desktop_positioncell_yaw_degrees": -166.747,
            "view_distance": VIEW_DISTANCE,
            "resolution": [1280, 720],
            "content": ["Morrowind.esm"],
            "weather": "Bitter Coast Region cloudy",
            "distant_terrain": False,
            "object_paging": False,
            "shadows": False,
        },
        "expected_near_reference": expected_fern,
        "fog_colored_horizon_is_incorrect_proven": False,
        "desktop_fog_colored_horizon_observed": True,
        "desktop_cloud_texture_and_fog_gradient_observed": True,
        "ps3_flat_atmosphere_observed": True,
        "ps3_complete_cloud_sky": False,
        "near_mixed_detail_priority_gap_proven": True,
        "near_harvestable_foliage_rendering_proven": False,
        "broad_world_complete": False,
        "single_player_start_to_visible_world_gate_complete": False,
        "tes3mp_start_to_visible_world_gate_complete": False,
        "physical_ps3_evidence": False,
        "hardware_package_created": False,
        "next_candidate": "prioritize_all_near_2048_mixed_detail_references_before_far_visible_scenery_then_verify_fern_and_nonvisible_activation",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1124_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"activations={len(activations)} nonvisible={len(nonvisible_activations)}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
