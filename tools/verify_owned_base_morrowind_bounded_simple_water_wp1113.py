#!/usr/bin/env python3
"""Verify repeated WP1113 bounded simple-water routing evidence."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1113-base-morrowind-bounded-simple-water-rpcs3-0002"
DEFAULT_REPEAT = ROOT / "reports/runtime/wp1113-base-morrowind-bounded-simple-water-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1113-owned-base-morrowind-bounded-simple-water-rpcs3-v1"
EBOOT_SHA256 = "c93dfb15b503f4e0977d3154cf3ec90a18dc8f97ba1a2a4a6718879029dd8f81"
PROGRAM_SHA256 = "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2"
BLANK = (245, 235, 224)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_ppm(path: Path) -> tuple[int, int, Counter[tuple[int, int, int]]]:
    parts = path.read_bytes().split(b"\n", 3)
    if len(parts) != 4 or parts[0] != b"P6" or parts[2] != b"255":
        raise ValueError(f"unsupported PPM: {path}")
    width, height = (int(value) for value in parts[1].split())
    pixels = parts[3]
    if len(pixels) != width * height * 3:
        raise ValueError(f"PPM payload length drifted: {path}")
    return width, height, Counter(zip(pixels[0::3], pixels[1::3], pixels[2::3]))


def load_run(path: Path) -> dict[str, object]:
    result = json.loads((path / "result.json").read_text(encoding="utf-8-sig"))
    tty = (path / "TTY.log").read_text(encoding="utf-8", errors="replace")
    panorama = path / "guest-terrain-branch-free-lighting-panorama-frame.ppm"
    width, height, colors = read_ppm(panorama)
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "panorama": panorama,
        "width": width,
        "height": height,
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
    output = args.output or evidence / "bounded-simple-water-verification.json"
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    run = load_run(evidence)
    repeat = load_run(repeat_path)
    geometry = re.compile(
        r"^OPENMW_PS3_WP1113_BOUNDED_SIMPLE_WATER schema=1 release_default=1 "
        r"prepared=1 shader_water=0 reflection=0 refraction=0 ripples=0 "
        r"vertices=6400 indices=9600 primitive=triangles normals=per_vertex "
        r"draw_callback=0$",
        re.MULTILINE,
    )
    route = re.compile(
        r"^OPENMW_PS3_WP1113_SIMPLE_WATER_ROUTE schema=1 release_default=1 "
        r"state=OpenMWPS3WaterEnvironment render_bin=OpenMWPS3WorldBin bin=0 "
        r"override=1 blend=alpha depth_write=0$",
        re.MULTILINE,
    )
    program = re.compile(
        rf"^OPENMW_PS3_WP1113_SIMPLE_WATER_PROGRAM schema=1 status=0 "
        rf"sha={PROGRAM_SHA256} mapped_program=world_lit downstream=1$",
        re.MULTILINE,
    )
    run_result = run["result"]
    repeat_result = repeat["result"]
    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1113"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1113_eboot_sha256") == EBOOT_SHA256
            and stage.get("bounded_simple_water_release_default") is True
            and stage.get("water_geometry_primitive") == "triangles"
            and stage.get("water_geometry_vertices") == 6400
            and stage.get("water_geometry_indices") == 9600
            and stage.get("water_draw_callback_removed") is True
            and stage.get("bounded_terrain_ring_preserved") is True
        ),
        "geometry_repeat": (
            len(geometry.findall(run["tty"])) == 1
            and len(geometry.findall(repeat["tty"])) == 1
        ),
        "route_repeat": (
            len(route.findall(run["tty"])) == 1
            and len(route.findall(repeat["tty"])) == 1
        ),
        "program_repeat": (
            len(program.findall(run["tty"])) == 1
            and len(program.findall(repeat["tty"])) == 1
            and run_result.get("wp1113_simple_water_downstream_accepted") is True
            and repeat_result.get("wp1113_simple_water_downstream_accepted") is True
        ),
        "accepted_route_repeat": (
            run_result.get("wp1061_gate_passed") is True
            and repeat_result.get("wp1061_gate_passed") is True
            and run_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and repeat_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and run_result.get("fatal_lines") == repeat_result.get("fatal_lines") == 0
            and run_result.get("cell_enomem_lines") == repeat_result.get("cell_enomem_lines") == 0
            and run_result.get("wp1055_std_bad_alloc_count") == repeat_result.get("wp1055_std_bad_alloc_count") == 0
        ),
        "terrain_ring_preserved": (
            run_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and repeat_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and run_result.get("native_world_present_world_draws") == 469
            and repeat_result.get("native_world_present_world_draws") == 469
        ),
        "residual_blank_persists": (
            (run["width"], run["height"]) == (1280, 720)
            and (repeat["width"], repeat["height"]) == (1280, 720)
            and run["colors"][BLANK] > 5000
            and repeat["colors"][BLANK] > 5000
        ),
        "session_completion_separate": (
            run_result.get("session_finished") is False
            and repeat_result.get("session_finished") is False
            and run_result.get("peaceful_shutdown_observed") is False
            and repeat_result.get("peaceful_shutdown_observed") is False
        ),
    }
    def summarize(loaded: dict[str, object]) -> dict[str, object]:
        result = loaded["result"]
        return {
            "evidence": str(loaded["path"].relative_to(ROOT)).replace("\\", "/"),
            "panorama_sha256": sha256_file(loaded["panorama"]),
            "blank_pixels": loaded["colors"][BLANK],
            "world_draws": result.get("native_world_present_world_draws"),
            "geometry_uploads": result.get("native_world_present_geometry_uploads"),
            "simulation_fps_average": result.get("wp1055_sim_fps_average"),
            "water_program_sha256": result.get("wp1113_simple_water_program_sha256"),
            "water_mapped_program": result.get("wp1113_simple_water_mapped_program"),
            "water_downstream_accepted": result.get("wp1113_simple_water_downstream_accepted"),
        }
    report = {
        "schema_version": 1,
        "work_package": "WP-1113",
        "passed": all(checks.values()),
        "classification": "simple_water_reaches_native_rsx_but_does_not_close_the_residual_blank",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "accepted_run": summarize(run),
        "repeat_run": summarize(repeat),
        "bounded_simple_water_accepted_on_rpcs3": True,
        "missing_water_submission_hypothesis_accepted": True,
        "water_explains_residual_blank_hypothesis_accepted": False,
        "session_completion_accepted": False,
        "broad_world_complete": False,
        "foliage_established": False,
        "physical_ps3_evidence": False,
        "next_candidate": "stationary_local_reference_settling",
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1113_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"water={run_result.get('wp1113_simple_water_mapped_program')}/"
        f"{int(bool(run_result.get('wp1113_simple_water_downstream_accepted')))} "
        f"blank={run['colors'][BLANK]}/{repeat['colors'][BLANK]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
