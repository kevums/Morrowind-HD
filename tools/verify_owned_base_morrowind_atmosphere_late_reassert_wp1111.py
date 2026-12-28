#!/usr/bin/env python3
"""Verify the repeated WP1111 late atmosphere reassert evidence."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1111-base-morrowind-atmosphere-late-reassert-rpcs3-0002"
DEFAULT_REPEAT = ROOT / "reports/runtime/wp1111-base-morrowind-atmosphere-late-reassert-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1111-owned-base-morrowind-atmosphere-late-reassert-rpcs3-v1"
EBOOT_SHA256 = "297eb559c7bd410f8982878a66d2129592c8346d96a63adb90b3b912928f7c22"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = (int(value) for value in parts[1].split())
    if len(parts[3]) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, parts[3]


def load_run(path: Path) -> dict[str, object]:
    result = json.loads((path / "result.json").read_text(encoding="utf-8-sig"))
    tty = (path / "TTY.log").read_text(encoding="utf-8", errors="replace")
    panorama_path = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    width, height, pixels = read_ppm(panorama_path)
    colors = Counter(map(tuple, zip(pixels[0::3], pixels[1::3], pixels[2::3])))
    return {
        "result": result,
        "tty": tty,
        "path": panorama_path,
        "width": width,
        "height": height,
        "pixels": pixels,
        "colors": colors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--repeat", type=Path, default=DEFAULT_REPEAT)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence.resolve(strict=True)
    repeat_path = args.repeat.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "atmosphere-late-reassert-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    run = load_run(evidence)
    repeat = load_run(repeat_path)
    packet_pattern = re.compile(
        r"^OPENMW_PS3_WP1111_ATMOSPHERE_PACKET_LOWERING schema=1 "
        r"release_default=1 sky_pass=0 source_cull=2 applied_cull=0 "
        r"source_blend=1 applied_blend=0 cloud_pass_affected=0$",
        re.MULTILINE,
    )
    late_pattern = re.compile(
        r"^OPENMW_PS3_WP1111_ATMOSPHERE_LATE_REASSERT schema=1 "
        r"release_default=1 sky_pass=0 after_texture_bind=1 "
        r"fragment_program=sky cull=none alpha_test=disabled "
        r"blend=disabled depth_test=enabled depth_func=lequal "
        r"depth_write=disabled cloud_pass_affected=0$",
        re.MULTILINE,
    )
    run_packet_count = len(packet_pattern.findall(run["tty"]))
    run_late_count = len(late_pattern.findall(run["tty"]))
    repeat_packet_count = len(packet_pattern.findall(repeat["tty"]))
    repeat_late_count = len(late_pattern.findall(repeat["tty"]))
    blue = (117, 160, 215)
    blank = (245, 235, 224)
    black = (0, 0, 0)
    run_result = run["result"]
    repeat_result = repeat["result"]
    run_colors = run["colors"]
    repeat_colors = repeat["colors"]
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1111"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1111_eboot_sha256") == EBOOT_SHA256
            and stage.get("atmosphere_late_reassert_release_default") is True
            and stage.get("atmosphere_pass0_reassert_after_texture_binding") is True
            and stage.get("atmosphere_pass0_fragment_program_reasserted") == "sky"
            and stage.get("cloud_pass2_late_path_preserved") is True
            and stage.get("non_sky_path_preserved") is True
        ),
        "runtime_markers_repeat": (
            run_packet_count == 1 and run_late_count == 1
            and repeat_packet_count == 1 and repeat_late_count == 1
        ),
        "accepted_route_gate": (
            run_result.get("passed") is True
            and run_result.get("wp1061_gate_passed") is True
            and run_result.get("wp1111_atmosphere_late_reassert_gate_passed") is True
            and run_result.get("wp1111_atmosphere_panorama_gate_passed") is True
            and run_result.get("fatal_lines") == 0
            and run_result.get("cell_enomem_lines") == 0
        ),
        "repaired_panorama": (
            (run["width"], run["height"]) == (1280, 720)
            and tuple(run["pixels"][:3]) == blue
            and run_colors[blue] == 48223
            and run_colors[blank] == 3618
            and run_colors[black] == 49
        ),
        "repaired_panorama_repeats": (
            (repeat["width"], repeat["height"]) == (1280, 720)
            and tuple(repeat["pixels"][:3]) == blue
            and repeat_colors[blue] == 50586
            and repeat_colors[blank] == 3619
            and repeat_colors[black] == 38
            and repeat_result.get("wp1111_atmosphere_panorama_gate_passed") is True
        ),
        "session_timeout_is_separate_open_gate": (
            run_result.get("timed_out") is True
            and repeat_result.get("timed_out") is True
            and run_result.get("session_finished") is False
            and repeat_result.get("session_finished") is False
            and run_result.get("peaceful_shutdown_observed") is False
            and repeat_result.get("peaceful_shutdown_observed") is False
        ),
    }
    report = {
        "schema_version": 1,
        "work_package": "WP-1111",
        "passed": all(checks.values()),
        "classification": "late_fragment_and_raster_reassert_restores_repeatable_atmosphere_output",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "runtime_marker_counts": {
            "accepted_packet_lowering": run_packet_count,
            "accepted_late_reassert": run_late_count,
            "repeat_packet_lowering": repeat_packet_count,
            "repeat_late_reassert": repeat_late_count,
        },
        "accepted_panorama": {
            "width": run["width"],
            "height": run["height"],
            "sha256": sha256_file(run["path"]),
            "top_left_rgb": list(run["pixels"][:3]),
            "sky_blue_pixels": run_colors[blue],
            "residual_blank_pixels": run_colors[blank],
            "black_pixels": run_colors[black],
        },
        "repeat_panorama": {
            "sha256": sha256_file(repeat["path"]),
            "top_left_rgb": list(repeat["pixels"][:3]),
            "sky_blue_pixels": repeat_colors[blue],
            "residual_blank_pixels": repeat_colors[blank],
            "black_pixels": repeat_colors[black],
        },
        "route": {
            "world_draws": run_result.get("native_world_present_world_draws"),
            "geometry_uploads": run_result.get("native_world_present_geometry_uploads"),
            "simulation_fps_average": run_result.get("wp1055_sim_fps_average"),
        },
        "atmosphere_repair_accepted_on_rpcs3": True,
        "session_completion_accepted": False,
        "broad_world_complete": False,
        "foliage_established": False,
        "physical_ps3_evidence": False,
        "next_candidate": "classify_residual_blank_exterior_region_and_missing_broad_world_coverage",
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1111_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"blue={run_colors[blue]} blank={run_colors[blank]} black={run_colors[black]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
