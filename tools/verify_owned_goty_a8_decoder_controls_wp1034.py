#!/usr/bin/env python3
"""Verify explicit RPCS3 decoder controls against the exact WP1028 A8 image."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as common
import verify_owned_goty_cloud_passive_a8_rpcs3_wp1026 as pixel_common


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
EXPECTED_STAGE_RESULT_SHA256 = "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc"
EXPECTED_CONFIG_BEFORE_SHA256 = "3f7abf5bbd7174ab8817dcb06c90f62efce3937f264143997cde2487cc272616"
EXPECTED_EFFECTIVE_CONFIG_SHA256 = {
    "recompiler": "3a9fe25730b6bb23a507646851afb739ff876bf59158c43ddb0f3f18325a1e93",
    "interpreter": EXPECTED_CONFIG_BEFORE_SHA256,
}
EXPECTED_DECODERS = {
    "recompiler": "Recompiler (LLVM)",
    "interpreter": "Interpreter (static)",
}
DEFAULT_EVIDENCE_DIRS = {
    "recompiler": ROOT
    / "reports/runtime/wp1034-cloud-finish-disabled-recompiler-a8-rpcs3-0001",
    "interpreter": ROOT
    / "reports/runtime/wp1034-cloud-finish-disabled-interpreter-a8-rpcs3-0001",
}
DEFAULT_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1028-owned-goty-cloud-finish-disabled-a8-rpcs3-v1/result.json"
)
PRESENT_RE = re.compile(
    r"OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=(\d+) "
    r"status=([a-z_]+) frames=(\d+) presents=(\d+) buffer=(\d+) "
    r"world_draws=(\d+) draws=(\d+) geometry_uploads=(\d+)"
)
GAMEPLAY_RE = re.compile(
    r"OPENMW_PS3_GAMEPLAY_PRESENT schema=1 status=presented "
    r"frames=(\d+) presents=(\d+) frame_world_draws=(\d+) "
    r"world_draws=(\d+) draws=(\d+) geometry_uploads=(\d+) rejected=(\d+)"
)
DECODER_RE = re.compile(r"^\s*PPU Decoder:\s*(.+?)\s*$", re.MULTILINE)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_run(directory: Path) -> dict[str, object]:
    result = json.loads((directory / "result.json").read_text(encoding="utf-8-sig"))
    rpcs3_log = (directory / "RPCS3.log").read_text(
        encoding="utf-8-sig", errors="replace"
    )
    tty = (directory / "TTY.log").read_text(encoding="utf-8", errors="replace")
    effective_config = (directory / "effective-config.yml").read_text(
        encoding="utf-8-sig"
    )
    presentation = [
        {
            "stage": int(match.group(1)),
            "status": match.group(2),
            "frames": int(match.group(3)),
            "presents": int(match.group(4)),
            "buffer": int(match.group(5)),
            "world_draws": int(match.group(6)),
            "draws": int(match.group(7)),
            "geometry_uploads": int(match.group(8)),
        }
        for match in PRESENT_RE.finditer(
            (directory / "guest-native-world-present-trace.txt").read_text(
                encoding="utf-8"
            )
        )
    ]
    gameplay = {
        int(match.group(1)): {
            "presents": int(match.group(2)),
            "frame_world_draws": int(match.group(3)),
            "world_draws": int(match.group(4)),
            "draws": int(match.group(5)),
            "geometry_uploads": int(match.group(6)),
            "rejected": int(match.group(7)),
        }
        for match in GAMEPLAY_RE.finditer(tty)
    }
    width, height, pixels = common.read_ppm(
        directory / "guest-door-transition-frame.ppm"
    )
    high_chroma = pixel_common.pixel_indices(
        pixels, lambda rgb: max(rgb) - min(rgb) >= 192
    )
    saturated = pixel_common.pixel_indices(
        pixels, lambda rgb: max(rgb) == 255 and min(rgb) == 0
    )
    return {
        "evidence": str(directory),
        "result": result,
        "decoder_log_matches": DECODER_RE.findall(rpcs3_log),
        "decoder_config_matches": DECODER_RE.findall(effective_config),
        "effective_config_sha256": sha256_file(directory / "effective-config.yml"),
        "config_backup_sha256": sha256_file(directory / "pretest-backup/config.yml"),
        "frame_sha256": sha256_file(directory / "guest-door-transition-frame.ppm"),
        "dimensions": [width, height],
        "high_chroma_pixels": len(high_chroma),
        "high_chroma_bounds": pixel_common.bounds(high_chroma, width),
        "saturated_primary_pixels": len(saturated),
        "saturated_primary_bounds": pixel_common.bounds(saturated, width),
        "presentation": presentation,
        "gameplay_frame_120": gameplay.get(120),
        "gameplay_frame_240": gameplay.get(240),
        "gameplay_frame_360": gameplay.get(360),
    }


def route_passed(run: dict[str, object]) -> bool:
    result = run["result"]
    assert isinstance(result, dict)
    return (
        result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("passed") is True
        and result.get("wp961_gate_passed") is True
        and result.get("wp961_destination_grid_x") == 16
        and result.get("wp961_destination_grid_y") == 4
        and result.get("wp961_post_transition_frame_world_draws") == 11
        and result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
    )


def verify(
    evidence_dirs: dict[str, Path], stage_result_path: Path
) -> dict[str, object]:
    resolved = {
        mode: path.resolve(strict=True) for mode, path in evidence_dirs.items()
    }
    stage_path = stage_result_path.resolve(strict=True)
    for directory in resolved.values():
        for relative in (
            "result.json",
            "RPCS3.log",
            "TTY.log",
            "effective-config.yml",
            "pretest-backup/config.yml",
            "guest-native-world-present-trace.txt",
            "guest-door-transition-frame.ppm",
        ):
            path = directory / relative
            if not path.is_file():
                raise FileNotFoundError(path)
    stage = json.loads(stage_path.read_text(encoding="utf-8-sig"))
    runs = {mode: read_run(path) for mode, path in resolved.items()}
    recompiler = runs["recompiler"]
    interpreter = runs["interpreter"]

    checks: dict[str, bool] = {}
    checks["exact_wp1028_artifact_retained"] = (
        sha256_file(stage_path) == EXPECTED_STAGE_RESULT_SHA256
        and stage.get("work_package") == "WP-1028"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and all(
            run["result"].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            for run in runs.values()
        )
    )
    checks["both_routes_pass_without_fatal"] = all(
        route_passed(run) for run in runs.values()
    )
    checks["requested_observed_and_logged_decoders_match"] = all(
        run["result"].get("ppu_decoder_requested") == EXPECTED_DECODERS[mode]
        and run["result"].get("ppu_decoder") == EXPECTED_DECODERS[mode]
        and run["result"].get("ppu_decoder_request_honored") is True
        and run["result"].get("ppu_decoder_observation_count") == 1
        and run["decoder_log_matches"] == [EXPECTED_DECODERS[mode]]
        and run["decoder_config_matches"] == [EXPECTED_DECODERS[mode]]
        for mode, run in runs.items()
    )
    checks["effective_configs_are_captured_and_hashed"] = all(
        run["result"].get("effective_config_captured") is True
        and run["effective_config_sha256"] == EXPECTED_EFFECTIVE_CONFIG_SHA256[mode]
        and run["result"].get("rpcs3_config_sha256_effective")
        == run["effective_config_sha256"]
        for mode, run in runs.items()
    )
    checks["same_pretest_config_for_both_controls"] = all(
        run["config_backup_sha256"] == EXPECTED_CONFIG_BEFORE_SHA256
        and run["result"].get("rpcs3_config_sha256_before")
        == EXPECTED_CONFIG_BEFORE_SHA256
        for run in runs.values()
    )
    checks["llvm_compilation_observation_matches_decoder"] = (
        recompiler["result"].get("llvm_compilation_observed") is True
        and interpreter["result"].get("llvm_compilation_observed") is False
    )
    checks["native_world_trace_sequences_are_valid"] = all(
        [record["stage"] for record in run["presentation"]] == [1, 2, 3, 4]
        and [record["status"] for record in run["presentation"]]
        == ["requested", "world_frame_ended", "filter_ready", "presented"]
        for run in runs.values()
    )
    checks["both_decoder_frames_are_clean"] = all(
        run["dimensions"] == [1280, 720]
        and run["high_chroma_pixels"] == 0
        and run["saturated_primary_pixels"] == 0
        for run in runs.values()
    )
    checks["decoder_modes_produce_distinct_timing_phases"] = (
        recompiler["result"].get("elapsed_seconds") == 973.655
        and interpreter["result"].get("elapsed_seconds") == 373.233
        and recompiler["presentation"][0]["frames"] == 33
        and interpreter["presentation"][0]["frames"] == 179
        and recompiler["frame_sha256"] != interpreter["frame_sha256"]
    )
    checks["delayed_native_world_entry_is_not_sufficient_for_corruption"] = (
        interpreter["presentation"][0]["frames"] > 173
        and interpreter["high_chroma_pixels"] == 0
        and interpreter["saturated_primary_pixels"] == 0
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
    )

    passed = all(checks.values())
    control_summaries = {}
    for mode, run in runs.items():
        result = run["result"]
        control_summaries[mode] = {
            key: value for key, value in run.items() if key != "result"
        }
        control_summaries[mode]["result_fields"] = {
            "ppu_decoder_requested": result["ppu_decoder_requested"],
            "ppu_decoder": result["ppu_decoder"],
            "ppu_decoder_request_honored": result[
                "ppu_decoder_request_honored"
            ],
            "ppu_decoder_observation_count": result[
                "ppu_decoder_observation_count"
            ],
            "rpcs3_config_sha256_before": result[
                "rpcs3_config_sha256_before"
            ],
            "rpcs3_config_sha256_effective": result[
                "rpcs3_config_sha256_effective"
            ],
            "llvm_compilation_observed": result["llvm_compilation_observed"],
            "elapsed_seconds": result["elapsed_seconds"],
            "wp961_post_transition_presented_frame": result[
                "wp961_post_transition_presented_frame"
            ],
            "passed": result["passed"],
        }
    return {
        "schema_version": 1,
        "work_package": "WP-1034",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "decoder_evidence_repaired_both_verified_modes_clean_delayed_entry_not_sufficient",
        "stage_result": str(stage_path),
        "stage_result_sha256": sha256_file(stage_path),
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "controls": control_summaries,
        "historical_corrupt_interpreter_requested_frame": 173,
        "wall_clock_ratio_recompiler_to_interpreter": (
            recompiler["result"]["elapsed_seconds"]
            / interpreter["result"]["elapsed_seconds"]
        ),
        "conclusions": {
            "runner_decoder_evidence_defect_repaired": True,
            "decoder_mode_proven_as_corruption_cause": False,
            "delayed_native_world_entry_proven_as_corruption_cause": False,
            "delayed_native_world_entry_is_sufficient": False,
            "a8_corruption_reproduced": False,
            "production_repair_selected": False,
        },
        "next_test": "audit_verified_interpreter_failure_seed_and_rpcs3_scheduler_nondeterminism_without_changing_production_renderer",
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--recompiler-evidence-dir",
        type=Path,
        default=DEFAULT_EVIDENCE_DIRS["recompiler"],
    )
    parser.add_argument(
        "--interpreter-evidence-dir",
        type=Path,
        default=DEFAULT_EVIDENCE_DIRS["interpreter"],
    )
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE_RESULT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        {
            "recompiler": args.recompiler_evidence_dir,
            "interpreter": args.interpreter_evidence_dir,
        },
        args.stage_result,
    )
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
