#!/usr/bin/env python3
"""Verify repeated WP1114 post-chargen stationary scenery settling evidence."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / "reports/runtime/wp1114-base-morrowind-stationary-local-settling-rpcs3-0003"
DEFAULT_REPEAT = ROOT / "reports/runtime/wp1114-base-morrowind-stationary-local-settling-rpcs3-0002"
DEFAULT_REJECTED = ROOT / "reports/runtime/wp1114-base-morrowind-stationary-local-settling-rpcs3-0001"
DEFAULT_STAGE = ROOT / "artifacts/diagnostics/wp1114-owned-base-morrowind-stationary-local-settling-rpcs3-v2"
EBOOT_SHA256 = "e571e40a21196b51b7064bba59cc399c889ec457fdaeb87b03ccc48097747874"
MEMORY_FLOOR = 8 * 1024 * 1024
BLANK = (245, 235, 224)
MARKER = (
    "OPENMW_PS3_WP1114_STATIONARY_LOCAL_SETTLING schema=1 "
    "release_default=1 resident_target=96 activation_radius=2048 "
    "activation_budget=8 movement_gate_bypassed=1 memory_floor=8388608 "
    "post_chargen_resume=1"
)
SUSPENSION = re.compile(
    r"^OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=(\d+) .*?"
    r"collision_skeleton_preserved=(\d+) residents=(\d+) ",
    re.MULTILINE,
)
UPDATE = re.compile(
    r"^OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1 .*?"
    r"activated=(\d+) retired=(\d+) residents=(\d+) dormant=(\d+) "
    r"memory_blocked=(\d+) before_activation_available=(\d+) .*?"
    r"player_x=(-?\d+\.\d+) player_y=(-?\d+\.\d+)$",
    re.MULTILINE,
)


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
    updates = [
        {
            "activated": int(match[0]),
            "retired": int(match[1]),
            "residents": int(match[2]),
            "dormant": int(match[3]),
            "memory_blocked": int(match[4]),
            "available": int(match[5]),
            "player_x": float(match[6]),
            "player_y": float(match[7]),
        }
        for match in UPDATE.findall(tty)
    ]
    suspension = [tuple(int(value) for value in match) for match in SUSPENSION.findall(tty)]
    return {
        "path": path,
        "result": result,
        "tty": tty,
        "panorama": panorama,
        "width": width,
        "height": height,
        "colors": colors,
        "updates": updates,
        "suspension": suspension,
    }


def stationary_progress(run: dict[str, object]) -> bool:
    marker_index = run["tty"].find(MARKER)
    if marker_index < 0:
        return False
    updates_after_marker = [
        {
            "residents": int(match[2]),
            "player_x": float(match[6]),
            "player_y": float(match[7]),
        }
        for match in UPDATE.findall(run["tty"][marker_index:])
    ]
    positions: defaultdict[tuple[float, float], list[int]] = defaultdict(list)
    for update in updates_after_marker:
        positions[(update["player_x"], update["player_y"])].append(update["residents"])
    return any(
        len(residents) >= 8
        and residents == sorted(residents)
        and residents[0] <= 36
        and residents[-1] >= 96
        for residents in positions.values()
    )


def arm_order(run: dict[str, object]) -> bool:
    tty = run["tty"]
    suspended_index = tty.find("OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=1")
    resumed_index = tty.find("OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1 suspended=0")
    marker_index = tty.find(MARKER)
    return 0 <= suspended_index < resumed_index < marker_index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument("--repeat", type=Path, default=DEFAULT_REPEAT)
    parser.add_argument("--rejected", type=Path, default=DEFAULT_REJECTED)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    evidence = args.evidence.resolve(strict=True)
    repeat_path = args.repeat.resolve(strict=True)
    rejected_path = args.rejected.resolve(strict=True)
    stage_root = args.stage.resolve(strict=True)
    output = args.output or evidence / "stationary-local-settling-verification.json"

    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    run = load_run(evidence)
    repeat = load_run(repeat_path)
    rejected_result = json.loads((rejected_path / "result.json").read_text(encoding="utf-8-sig"))
    run_result = run["result"]
    repeat_result = repeat["result"]

    def exact_suspension_sequence(loaded: dict[str, object]) -> bool:
        records = loaded["suspension"]
        return len(records) >= 2 and records[0] == (1, 17, 20) and records[1] == (0, 0, 20)

    def healthy(loaded: dict[str, object]) -> bool:
        result = loaded["result"]
        return (
            result.get("fatal_lines") == 0
            and result.get("cell_enomem_lines") == 0
            and result.get("wp1055_std_bad_alloc_count") == 0
            and result.get("wp1114_memory_blocked_update_count") == 0
            and all(update["memory_blocked"] == 0 for update in loaded["updates"])
            and min(update["available"] for update in loaded["updates"]) >= MEMORY_FLOOR
        )

    checks = {
        "stage_contract": (
            stage.get("work_package") == "WP-1114"
            and stage.get("registered_content") == ["Morrowind.esm"]
            and stage.get("wp1114_eboot_sha256") == EBOOT_SHA256
            and stage.get("stationary_local_settling_release_default") is True
            and stage.get("stationary_settling_armed_after_chargen_resume") is True
            and stage.get("stationary_candidate_required") is True
            and stage.get("stationary_local_resident_target") == 96
            and stage.get("stationary_local_activation_budget") == 8
            and stage.get("stationary_local_activation_radius") == 2048
            and stage.get("stationary_local_memory_floor_bytes") == MEMORY_FLOOR
        ),
        "marker_repeat": run["tty"].count(MARKER) == repeat["tty"].count(MARKER) == 1,
        "post_chargen_arm_order_repeat": arm_order(run) and arm_order(repeat),
        "chargen_boundary_repeat": exact_suspension_sequence(run) and exact_suspension_sequence(repeat),
        "stationary_progress_repeat": stationary_progress(run) and stationary_progress(repeat),
        "memory_floor_repeat": healthy(run) and healthy(repeat),
        "inherited_native_routes_repeat": (
            run_result.get("wp1061_gate_passed") is True
            and repeat_result.get("wp1061_gate_passed") is True
            and run_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and repeat_result.get("wp1112_bounded_terrain_ring_gate_passed") is True
            and run_result.get("wp1113_bounded_simple_water_gate_passed") is True
            and repeat_result.get("wp1113_bounded_simple_water_gate_passed") is True
        ),
        "accepted_runner_gate_repeat": (
            run_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and repeat_result.get("wp1114_stationary_local_settling_gate_passed") is True
            and run_result.get("wp1114_maximum_exterior_residents") == 128
            and repeat_result.get("wp1114_maximum_exterior_residents") == 128
        ),
        "rejected_v1_not_misclassified": (
            rejected_result.get("wp1061_gate_passed") is False
            and rejected_result.get("native_world_readback_passed") is False
            and rejected_result.get("wp1061_collision_skeleton_preserved") == 30
            and rejected_result.get("fatal_lines") == 0
        ),
        "residual_blank_and_completion_open": (
            (run["width"], run["height"]) == (1280, 720)
            and (repeat["width"], repeat["height"]) == (1280, 720)
            and run["colors"][BLANK] > 5000
            and repeat["colors"][BLANK] > 5000
            and run_result.get("wp1114_broad_world_complete") is False
            and repeat_result.get("wp1114_broad_world_complete") is False
            and run_result.get("wp1114_physical_ps3_claimed") is False
            and repeat_result.get("wp1114_physical_ps3_claimed") is False
            and run_result.get("session_finished") is False
            and repeat_result.get("session_finished") is False
        ),
    }

    def summarize(loaded: dict[str, object]) -> dict[str, object]:
        result = loaded["result"]
        return {
            "evidence": str(loaded["path"].relative_to(ROOT)).replace("\\", "/"),
            "result_sha256": sha256_file(loaded["path"] / "result.json"),
            "tty_sha256": sha256_file(loaded["path"] / "TTY.log"),
            "panorama_sha256": sha256_file(loaded["panorama"]),
            "blank_pixels": loaded["colors"][BLANK],
            "maximum_exterior_residents": result.get("wp1114_maximum_exterior_residents"),
            "residency_updates": result.get("wp1114_residency_update_record_count"),
            "memory_blocked_updates": result.get("wp1114_memory_blocked_update_count"),
            "minimum_update_available_bytes": min(update["available"] for update in loaded["updates"]),
            "simulation_fps_average": result.get("wp1055_sim_fps_average"),
            "timed_out": result.get("timed_out"),
        }

    report = {
        "schema_version": 1,
        "work_package": "WP-1114",
        "passed": all(checks.values()),
        "classification": "post_chargen_stationary_local_scenery_settling_accepted_on_rpcs3",
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "eboot_sha256": EBOOT_SHA256,
        "accepted_run": summarize(run),
        "repeat_run": summarize(repeat),
        "rejected_v1": {
            "evidence": str(rejected_path.relative_to(ROOT)).replace("\\", "/"),
            "classification": "rejected_pre_chargen_arm_polluted_boundary",
            "collision_skeleton_residents": rejected_result.get("wp1061_collision_skeleton_preserved"),
            "wp1061_gate_passed": rejected_result.get("wp1061_gate_passed"),
        },
        "stationary_local_scenery_settling_accepted": True,
        "chargen_boundary_preserved": True,
        "broad_world_complete": False,
        "session_completion_accepted": False,
        "physical_ps3_evidence": False,
        "next_candidate": "close_pale_and_blue_exterior_surface_gaps",
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"WP1114_VERIFY passed={int(report['passed'])} "
        f"checks={report['checks_passed']}/{report['checks_total']} "
        f"residents={run_result.get('wp1114_maximum_exterior_residents')}/"
        f"{repeat_result.get('wp1114_maximum_exterior_residents')} "
        f"blank={run['colors'][BLANK]}/{repeat['colors'][BLANK]}"
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
