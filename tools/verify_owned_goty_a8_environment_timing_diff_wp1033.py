#!/usr/bin/env python3
"""Verify WP1033 failing-versus-clean exact-WP1028 evidence differential."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
EXPECTED_STAGE_RESULT_SHA256 = "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc"
EXPECTED_ACTIVE_CONFIG_SHA256 = "3f7abf5bbd7174ab8817dcb06c90f62efce3937f264143997cde2487cc272616"
DEFAULT_EVIDENCE_DIRS = [
    ROOT / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0001",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0002",
    ROOT / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0003",
]
DEFAULT_STAGE_RESULT = (
    ROOT
    / "artifacts/diagnostics/wp1028-owned-goty-cloud-finish-disabled-a8-rpcs3-v1/result.json"
)
WP1032_VERIFICATION = (
    ROOT
    / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0003/cloud-finish-disabled-positive-control-verification.json"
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
DOOR_READBACK_RE = re.compile(
    r"OPENMW_PS3_WP961_DOOR_READBACK schema=1 buffer=(\d+) captured=1"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def required_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, flags=re.MULTILINE)
    if match is None:
        raise ValueError(f"required RPCS3 log field is missing: {pattern}")
    return match.group(1).strip().strip("\"")


def read_run(directory: Path) -> dict[str, object]:
    result = json.loads((directory / "result.json").read_text(encoding="utf-8-sig"))
    tty = (directory / "TTY.log").read_text(encoding="utf-8", errors="replace")
    rpcs3_log = (directory / "RPCS3.log").read_text(
        encoding="utf-8-sig", errors="replace"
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
    door_match = DOOR_READBACK_RE.search(tty)
    if door_match is None:
        raise ValueError(f"door readback record missing: {directory}")
    config_backup = directory / "pretest-backup/config.yml"
    if not config_backup.is_file():
        raise FileNotFoundError(config_backup)
    return {
        "evidence": str(directory),
        "result": result,
        "presentation": presentation,
        "gameplay": gameplay,
        "door_readback_buffer": int(door_match.group(1)),
        "config_backup_sha256": sha256_file(config_backup),
        "environment": {
            "rpcs3_version": required_match(r"^(RPCS3 v[^\r\n]+)$", rpcs3_log),
            "operating_system": required_match(
                r"^(Operating system:[^\r\n]+)$", rpcs3_log
            ),
            "gpu_and_driver": required_match(
                r"(Found Vulkan-compatible GPU: '[^']+' running on driver [^\r\n]+)",
                rpcs3_log,
            ),
            "ppu_decoder_logged": required_match(
                r"^\s*PPU Decoder:\s*(.+?)\s*$", rpcs3_log
            ),
            "renderer_logged": required_match(
                r"^\s*Renderer:\s*(Vulkan)\s*$", rpcs3_log
            ),
            "shader_mode_logged": required_match(
                r"^\s*Shader Mode:\s*(.+?)\s*$", rpcs3_log
            ),
            "vsync_mode_logged": required_match(
                r"^\s*VSync Mode:\s*(.+?)\s*$", rpcs3_log
            ),
            "on_disk_shader_cache_disabled_logged": required_match(
                r"^\s*Disable On-Disk Shader Cache:\s*(.+?)\s*$", rpcs3_log
            ),
        },
    }


def verify(evidence_dirs: list[Path], stage_result_path: Path) -> dict[str, object]:
    if len(evidence_dirs) != 4:
        raise ValueError("WP1033 requires one corrupt and three clean exact-WP1028 runs")
    resolved = [path.resolve(strict=True) for path in evidence_dirs]
    stage_path = stage_result_path.resolve(strict=True)
    for directory in resolved:
        for relative in (
            "result.json",
            "TTY.log",
            "RPCS3.log",
            "guest-native-world-present-trace.txt",
            "pretest-backup/config.yml",
        ):
            path = directory / relative
            if not path.is_file():
                raise FileNotFoundError(path)
    for path in (stage_path, WP1032_VERIFICATION):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_path.read_text(encoding="utf-8-sig"))
    wp1032 = json.loads(WP1032_VERIFICATION.read_text(encoding="utf-8"))
    runs = [read_run(directory) for directory in resolved]
    failing = runs[0]
    clean = runs[1:]
    requested = [run["presentation"][0] for run in runs]
    presented = [run["presentation"][-1] for run in runs]
    environments = [run["environment"] for run in runs]

    delay_relations = []
    for clean_requested in requested[1:]:
        frame_delta = requested[0]["frames"] - clean_requested["frames"]
        draw_delta = requested[0]["draws"] - clean_requested["draws"]
        upload_delta = (
            requested[0]["geometry_uploads"]
            - clean_requested["geometry_uploads"]
        )
        delay_relations.append(
            {
                "frame_delta": frame_delta,
                "draw_delta": draw_delta,
                "geometry_upload_delta": upload_delta,
                "draws_per_delayed_frame": draw_delta / frame_delta,
                "geometry_uploads_per_delayed_frame": upload_delta / frame_delta,
            }
        )

    frame_120 = [run["gameplay"][120] for run in runs]
    frame_240 = [run["gameplay"][240] for run in runs]
    frame_360 = [run["gameplay"][360] for run in runs]
    clean_elapsed = [run["result"]["elapsed_seconds"] for run in clean]
    metadata_decoders = [run["result"]["ppu_decoder"] for run in runs]
    logged_decoders = [run["environment"]["ppu_decoder_logged"] for run in runs]

    checks: dict[str, bool] = {}
    checks["wp1032_source_evidence_is_accepted"] = (
        wp1032.get("passed") is True
        and wp1032.get("failure_count") == 1
        and wp1032.get("current_repeat_failure_count") == 0
    )
    checks["exact_artifact_and_stage_are_retained"] = (
        sha256_file(stage_path) == EXPECTED_STAGE_RESULT_SHA256
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and all(
            run["result"].get("eboot_sha256") == EXPECTED_EBOOT_SHA256
            for run in runs
        )
    )
    checks["active_config_backup_is_identical"] = all(
        run["config_backup_sha256"] == EXPECTED_ACTIVE_CONFIG_SHA256 for run in runs
    )
    checks["logged_rpcs3_environment_is_identical"] = all(
        environment == environments[0] for environment in environments[1:]
    )
    checks["logged_decoder_is_interpreter"] = all(
        decoder == "Interpreter (static)" for decoder in logged_decoders
    )
    checks["result_decoder_metadata_is_wrong_in_all_runs"] = (
        all(decoder == "Recompiler (LLVM)" for decoder in metadata_decoders)
        and metadata_decoders != logged_decoders
    )
    checks["native_world_trace_sequences_are_valid"] = all(
        [record["stage"] for record in run["presentation"]] == [1, 2, 3, 4]
        and [record["status"] for record in run["presentation"]]
        == ["requested", "world_frame_ended", "filter_ready", "presented"]
        for run in runs
    )
    checks["corrupt_run_has_delayed_native_world_entry"] = (
        requested[0]["frames"] == 173
        and [record["frames"] for record in requested[1:]] == [151, 150, 150]
        and presented[0]["frames"] == 174
        and [record["frames"] for record in presented[1:]] == [152, 151, 151]
    )
    checks["delay_maps_exactly_to_ui_submission_counts"] = all(
        relation["frame_delta"] in (22, 23)
        and relation["draws_per_delayed_frame"] == 21
        and relation["geometry_uploads_per_delayed_frame"] == 1
        for relation in delay_relations
    )
    checks["fixed_frame_world_submission_phase_differs"] = (
        frame_240[0]["world_draws"] == 477
        and max(sample["world_draws"] for sample in frame_240[1:]) >= 638
        and frame_360[0]["draws"] == 22568
        and min(sample["draws"] for sample in frame_360[1:]) == 24493
        and frame_360[0]["geometry_uploads"] == 17258
        and min(sample["geometry_uploads"] for sample in frame_360[1:]) == 19435
    )
    checks["buffer_parity_does_not_distinguish_failure"] = (
        failing["door_readback_buffer"] == 1
        and [run["door_readback_buffer"] for run in clean] == [0, 0, 1]
    )
    checks["elapsed_time_is_consistent_with_delayed_entry"] = (
        failing["result"]["elapsed_seconds"] == 368.167
        and failing["result"]["elapsed_seconds"] > max(clean_elapsed)
    )
    checks["product_and_physical_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1033",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "corruption_tracks_delayed_native_world_entry_and_submission_phase_decoder_metadata_invalid",
        "stage_result": str(stage_path),
        "stage_result_sha256": sha256_file(stage_path),
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "environment": environments[0],
        "result_ppu_decoder_metadata": metadata_decoders,
        "effective_ppu_decoder_from_rpcs3_log": logged_decoders,
        "active_config_backup_sha256": EXPECTED_ACTIVE_CONFIG_SHA256,
        "native_world_requested": requested,
        "native_world_presented": presented,
        "delayed_entry_relations": delay_relations,
        "gameplay_frame_120": frame_120,
        "gameplay_frame_240": frame_240,
        "gameplay_frame_360": frame_360,
        "door_readback_buffers": [run["door_readback_buffer"] for run in runs],
        "elapsed_seconds": [run["result"]["elapsed_seconds"] for run in runs],
        "corrupt_run_candidate": {
            "candidate": "native_world_entry_frame_and_cumulative_submission_phase",
            "causal_proof": False,
            "host_resource_contention_telemetry_captured": False,
            "configuration_difference_found": False,
            "buffer_parity_difference_found": False,
        },
        "runner_evidence_defect": {
            "structured_result_claims": "Recompiler (LLVM)",
            "rpcs3_log_proves": "Interpreter (static)",
            "affects_all_four_runs": True,
            "explains_corrupt_vs_clean_difference": False,
            "must_fix_before_controlled_decoder_timing_test": True,
        },
        "next_test": "fix_active_rpcs3_decoder_selection_and_verify_recompiler_interpreter_timing_controls",
        "production_behavior_changed": False,
        "production_repair_selected": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", action="append", type=Path)
    parser.add_argument("--stage-result", type=Path, default=DEFAULT_STAGE_RESULT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir or DEFAULT_EVIDENCE_DIRS, args.stage_result)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
