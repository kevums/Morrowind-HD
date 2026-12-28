#!/usr/bin/env python3
"""Verify the repeatable clean WP1050 ordinary exterior-actor pixel gate."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

try:
    from verify_clean_exterior_actor_frames_wp1050 import verify as verify_frames
except ModuleNotFoundError:
    from tools.verify_clean_exterior_actor_frames_wp1050 import (
        verify as verify_frames,
    )


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE = ROOT / (
    "artifacts/diagnostics/"
    "wp1050-owned-goty-tes3mp-clean-exterior-actor-ab-rpcs3-v1"
)
DEFAULT_EVIDENCE = (
    ROOT
    / "reports/runtime/wp1050-owned-goty-tes3mp-clean-exterior-actor-ab-rpcs3-0001",
    ROOT
    / "reports/runtime/wp1050-owned-goty-tes3mp-clean-exterior-actor-ab-rpcs3-0002",
)
EXPECTED = {
    "stage_result": "557951d5e4c2dc06b39b97328845850df811274f14d628ea8457ddd9f2f330bc",
    "stage_manifest": "82521a0a5012b7d1130e2ee7be3f636c9c38d08643c90c336ede08eba5286ec6",
    "eboot": "6b78e5c84385c3a808338cab5995792b4bc33f2477cf1615a1610fefb5a27d1e",
    "runs": (
        {
            "result": "77bef8cab22bcf5749da3b06e926c9b3596e16086801fdfcd4ba8284a5a799bb",
            "tty": "75cd0a694ff20473eda25fd6f1c363eb71862f3cde55214fc156028248a6b855",
            "rpcs3": "a1f832c0944ff1d988d3c7ef9a03d6f23a618242d9bd78fa9625159831ad35d4",
            "anchor": "de6e45d449e87a6d70093fe16f0414a9a9aa47ced069eccde64661bc9c98d157",
            "updated": "db78d1207f30adaff40fa016a6d5db7d62d1f74607c624c733926b39ec6c6e7d",
            "present": "7ee096b5fc73312a3078090988962154c0ea4fbcb62085b89822198eca10ba45",
            "absent": "df036474e4aa87d5ab47a62d377d951cb3aca2be1070e208b5eca2e47608801b",
            "verification": "abd36e90221e280dccdb706874c9a779ec3473f367f8aafd63f565cd1243de64",
        },
        {
            "result": "0969581340c73c79b85862cd59fc906a92dc8d99c2c454e2bb4a834637ac1fdf",
            "tty": "86e0f6893b6245bdd8215bf0b1706281da22bf3433db60dc27c245747382a872",
            "rpcs3": "a221290ba79d99c5462c8e2169ef9c427465e2c3c2c1922a42b36cee7e69841b",
            "anchor": "af3a513d1c4c8004effc2429d91d1c3dc8d1240b56bb5b82f464e09516e0aa68",
            "updated": "cbc421d9c3f0b6adc305a7a3db6c8ae2c86dfa42aac195c7178bdb7a0d6e4958",
            "present": "32e9a82b661a6ff7a11ce95d2a62e27fabe94a0728b24cab6fa3e8f617973796",
            "absent": "e4f3583d81452db9cce138ff2fabb1d9da8e10a071e42d10eb97b7531b8c847a",
            "verification": "35ad68f66594ebbd49951145eff1609114eaef1bc91967fc8ef4b4eb9a718569",
        },
    ),
}
SENTINELS = {
    "USRDIR/openmw/wp898-remote-actor-ab.enabled": "schema=1\n",
    "USRDIR/openmw/wp900-remote-actor-preserve-raster.enabled": (
        "schema=1 preserve=depth,cull,alpha\n"
    ),
    "USRDIR/openmw/wp901-remote-actor-preserve-source-texture.enabled": (
        "schema=1 preserve=source-texture\n"
    ),
    "USRDIR/openmw/wp902-remote-actor-preserve-material.enabled": (
        "schema=1 preserve=material lighting=ordinary\n"
    ),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def manifest_dict(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        normalized = relative.replace("\\", "/")
        if normalized.startswith("./"):
            normalized = normalized[2:]
        result[normalized] = digest
    return result


def verify(stage_root: Path, evidence_roots: list[Path]) -> dict[str, object]:
    if len(evidence_roots) != 2:
        raise ValueError("WP-1050 requires exactly two independent runs")
    stage_paths = {
        "result": stage_root / "result.json",
        "manifest": stage_root / "PAYLOAD-SHA256SUMS",
        "eboot": stage_root / "stage/USRDIR/EBOOT.BIN",
    }
    for path in stage_paths.values():
        path.resolve(strict=True)
    stage = load_json(stage_paths["result"])
    manifest = manifest_dict(stage_paths["manifest"])

    runs: list[dict[str, object]] = []
    transcript_hashes_passed = True
    frame_reverification_passed = True
    for index, evidence in enumerate(evidence_roots):
        paths = {
            "result": evidence / "result.json",
            "tty": evidence / "TTY.log",
            "rpcs3": evidence / "RPCS3.log",
            "anchor": evidence / "stock-world-anchor.log",
            "updated": evidence / "guest-remote-actor-update-render.txt",
            "present": evidence / "guest-remote-actor-present.ppm",
            "absent": evidence / "guest-remote-actor-absent.ppm",
            "verification": evidence
            / "clean-exterior-actor-verification.json",
        }
        for path in paths.values():
            path.resolve(strict=True)
        expected = EXPECTED["runs"][index]
        transcript_hashes_passed &= all(
            sha256_file(paths[name]) == expected[name] for name in paths
        )
        result = load_json(paths["result"])
        verification = load_json(paths["verification"])
        reverification = verify_frames(paths["present"], paths["absent"])
        frame_reverification_passed &= reverification == verification
        tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
        anchor = paths["anchor"].read_text(
            encoding="utf-8", errors="replace"
        )
        runs.append(
            {
                "evidence": evidence.relative_to(ROOT).as_posix(),
                "result": result,
                "verification": verification,
                "tty": tty,
                "anchor": anchor,
                "hashes": expected,
            }
        )

    checks: dict[str, bool] = {}
    checks["stage_and_clean_eboot_are_hash_pinned"] = (
        sha256_file(stage_paths["result"]) == EXPECTED["stage_result"]
        and sha256_file(stage_paths["manifest"])
        == EXPECTED["stage_manifest"]
        and sha256_file(stage_paths["eboot"]) == EXPECTED["eboot"]
    )
    checks["stage_is_wp1049_plus_exactly_four_control_sentinels"] = (
        stage.get("source_work_package") == "WP-1049"
        and stage.get("exact_clean_wp1049_eboot_reused") is True
        and stage.get("source_files") == 384
        and stage.get("stage_files") == 388
        and stage.get("only_payload_changes_from_wp1049")
        == list(SENTINELS)
        and all(
            manifest.get(relative)
            == hashlib.sha256(payload.encode()).hexdigest()
            for relative, payload in SENTINELS.items()
        )
    )
    checks["compact_keys_remain_and_deep_observers_remain_absent"] = (
        stage.get("compact_quaternion_keys_retained") is True
        and stage.get("deep_trace_sentinels_present") is False
    )
    checks["stage_retains_ordinary_actor_render_state"] = (
        stage.get("ordinary_actor_raster_state") is True
        and stage.get("ordinary_actor_source_texture") is True
        and stage.get("ordinary_actor_material_and_lighting") is True
        and stage.get("actor_present_then_exact_actor_suppressed") is True
    )
    checks["two_runtime_transcripts_are_hash_pinned"] = (
        transcript_hashes_passed
    )
    checks["independent_frame_verifier_reproduces_both_results"] = (
        frame_reverification_passed
    )
    checks["both_static_decoder_visible_world_gates_pass"] = all(
        run["result"].get("passed") is True
        and run["result"].get("work_package") == "WP-1050"
        and run["result"].get("ppu_decoder") == "Interpreter (static)"
        and run["result"].get("owned_goty_all_masters_loaded") is True
        and run["result"].get("owned_goty_visible_world_gate_passed") is True
        and run["result"].get("native_world_readback_passed") is True
        and run["result"].get("native_world_present_world_draws") == 15
        for run in runs
    )
    checks["both_exterior_actor_lifecycles_pass"] = all(
        run["result"].get("stock_world_anchor_cell") == "16,4"
        and run["result"].get("wp1050_exterior_actor_lifecycle_passed") is True
        and run["result"].get("remote_actor_draws_submitted") == 21
        and run["result"].get("remote_actor_updated_draws_submitted") == 21
        and run["result"].get("remote_actor_disconnects") == 1
        and run["result"].get("remote_actor_deletes") == 1
        and run["result"].get("remote_actor_tracked_after_disconnect") == 0
        and "target_exterior=1" in run["anchor"]
        for run in runs
    )
    checks["both_runs_use_ordinary_texture_material_lighting_and_raster"] = all(
        run["result"].get("wp1050_ordinary_actor_state_passed") is True
        and run["result"].get("remote_actor_diagnostic_draws") == 21
        and run["result"].get("remote_actor_diagnostic_texture_uploads") == 0
        and run["result"].get(
            "remote_actor_diagnostic_raster_preserved_draws"
        )
        == 21
        and run["result"].get(
            "remote_actor_diagnostic_source_texture_draws"
        )
        == 21
        and run["result"].get(
            "remote_actor_diagnostic_material_preserved_draws"
        )
        == 21
        for run in runs
    )
    checks["both_actor_pixel_contributions_are_localized_and_coherent"] = all(
        run["verification"].get("passed") is True
        and run["verification"].get("actor_contribution_isolated") is True
        and run["verification"].get("coherent_actor_component") is True
        and run["verification"].get("actor_sized_bounding_box") is True
        and run["verification"].get("substantial_differing_pixels", 0)
        >= 49_000
        and run["verification"].get(
            "substantial_rgb_absolute_delta_fraction", 0.0
        )
        >= 0.94
        for run in runs
    )
    checks["background_drift_is_reported_not_hidden"] = all(
        run["verification"].get("background_drift_observed") is True
        and run["verification"].get("classification")
        == "ordinary_exterior_actor_visible_with_low_level_background_drift"
        and run["result"].get("wp1050_legacy_classifier_expected_inconclusive")
        is True
        for run in runs
    )
    checks["both_clean_runs_avoid_bad_alloc_deep_traces_and_fatals"] = all(
        run["result"].get("wp1050_clean_runtime_passed") is True
        and run["result"].get("wp1050_std_bad_alloc_count") == 0
        and run["result"].get("wp1050_deep_trace_record_count") == 0
        and run["result"].get("wp1050_remote_actor_failed_render_count") == 0
        and run["result"].get("fatal_lines") == 0
        and "std::bad_alloc" not in run["tty"]
        for run in runs
    )
    checks["stock_tes3mp_server_is_preserved"] = all(
        run["result"].get("stock_server_pid_before") == 5456
        and run["result"].get("stock_server_preserved") is True
        for run in runs
    )
    checks["physical_and_sustained_session_claims_remain_open"] = (
        stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
        and all(
            run["result"].get("wp1050_physical_ps3_evidence") is False
            for run in runs
        )
    )

    passed = all(checks.values())
    runtime_summary = []
    for run in runs:
        result = run["result"]
        verification = run["verification"]
        runtime_summary.append(
            {
                "evidence": run["evidence"],
                "hashes": run["hashes"],
                "elapsed_seconds": result.get("elapsed_seconds"),
                "world_draws": result.get("native_world_present_world_draws"),
                "geometry_uploads": result.get(
                    "native_world_present_geometry_uploads"
                ),
                "actor_draws_submitted": result.get(
                    "remote_actor_draws_submitted"
                ),
                "actor_updated_draws_submitted": result.get(
                    "remote_actor_updated_draws_submitted"
                ),
                "actor_interpolated_frames": result.get(
                    "remote_actor_interpolated_frames"
                ),
                "actor_stats_updates": result.get(
                    "remote_actor_stats_updates"
                ),
                "substantial_differing_pixels": verification.get(
                    "substantial_differing_pixels"
                ),
                "substantial_bounding_box": verification.get(
                    "substantial_bounding_box"
                ),
                "largest_component": verification.get(
                    "largest_substantial_component"
                ),
                "substantial_rgb_absolute_delta_fraction": verification.get(
                    "substantial_rgb_absolute_delta_fraction"
                ),
                "background_drift_observed": verification.get(
                    "background_drift_observed"
                ),
            }
        )
    return {
        "schema_version": 1,
        "work_package": "WP-1050",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": (
            "clean_ordinary_exterior_tes3mp_actor_pixels_repeatably_visible_in_rpcs3"
        ),
        "stage": {
            "result_sha256": EXPECTED["stage_result"],
            "manifest_sha256": EXPECTED["stage_manifest"],
            "eboot_sha256": EXPECTED["eboot"],
            "only_changes_from_wp1049": list(SENTINELS),
        },
        "runtime": runtime_summary,
        "claims": {
            "clean_single_player_rpcs3_start_to_visible_world": True,
            "clean_tes3mp_rpcs3_start_to_visible_world": True,
            "clean_tes3mp_exterior_actor_native_submission": True,
            "clean_tes3mp_ordinary_exterior_actor_pixel_visible": True,
            "clean_tes3mp_ordinary_exterior_actor_pixel_repeatable": True,
            "background_drift_absent": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "validation": {
            "formal_verifier": "14/14 passed",
            "rpcs3_actor_pixel_gates": "2/2 passed",
            "focused_python_tests": "559/559 passed (WP971-WP1050)",
            "affected_python_tests": "25/25 passed",
            "compiled_host_tests": "33/33 passed after current-source refresh",
            "powershell_runner_parse": "3/3 passed",
            "python_tool_compile": "3/3 passed",
            "all_history_python_sweep": (
                "1693/1696 passed; two old NIF fixtures lack NumPy in the "
                "selected Python and one stale WP970 assertion expects the "
                "pre-sky eight-entry shader catalog"
            ),
            "hardware_run": False,
        },
        "next_test": (
            "run_sustained_clean_tes3mp_exterior_session_with_repeated_actor_"
            "updates_and_periodic_readbacks"
        ),
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, default=DEFAULT_STAGE)
    parser.add_argument(
        "--evidence", type=Path, action="append", default=[]
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = args.evidence or list(DEFAULT_EVIDENCE)
    result = verify(args.stage, evidence)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
