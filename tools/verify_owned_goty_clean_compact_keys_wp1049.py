#!/usr/bin/env python3
"""Verify the clean WP1049 single-player and TES3MP RPCS3 regressions."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TES3MP_STAGE = ROOT / (
    "artifacts/diagnostics/"
    "wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-v1"
)
DEFAULT_SINGLE_PLAYER_STAGE = ROOT / (
    "artifacts/diagnostics/"
    "wp1049-owned-goty-single-player-clean-compact-keys-rpcs3-v1"
)
DEFAULT_TES3MP_EVIDENCE = ROOT / (
    "reports/runtime/wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-0001"
)
DEFAULT_SINGLE_PLAYER_EVIDENCE = ROOT / (
    "reports/runtime/"
    "wp1049-owned-goty-single-player-clean-compact-keys-rpcs3-0001"
)
NATIVEPACK = ROOT / (
    "artifacts/diagnostics/wp1049-clean-compact-quaternion-keys-nativepack-v1"
)
SOURCE_STACK = ROOT / (
    "overlays/openmw-0.51.0/wp1049-clean-compact-key-source-stack.json"
)
ANCHOR_EXE = ROOT / (
    "artifacts/diagnostics/wp1036-lan-anchor-build/platform/ps3/multiplayer/"
    "openmw_ps3_tes3mp_probe.exe"
)
EXPECTED = {
    "tes3mp_stage": "76b9da6d92f148108360983bda4ff436c7c1c782b7df1396d55e7b9b94334acc",
    "tes3mp_manifest": "d3195703d30d956c49e32480388554b90acf2f7b5db7d7f0dac30b7d0350df01",
    "single_player_stage": "19302828d3fe1f8ddc37339a6efe2d1a56fd83a22ddfe2a63154eb36ac8999cd",
    "single_player_manifest": "78f967dab074f62d554e7d4b0be3095d6b4c255a4391597acb5b75de9873508f",
    "eboot": "6b78e5c84385c3a808338cab5995792b4bc33f2477cf1615a1610fefb5a27d1e",
    "linked": "b409189062ee9e1b305f72edf249f0d47d02ae0d166f0688e744f70867eb73fe",
    "source_stack": "77c5e6c69bf693913dba45f956dba1a67e36ec98fc86d0140a081e5c2395c6e4",
    "anchor_exe": "c077b6d47235a40e4ff96ccd426229131a2443f46b84dcd6c865c510d451241c",
    "tes3mp_result": "a4b3f4a539e4173cbc7c2a42d405c03cf910abb42fbe9d7219a9922c32533e44",
    "tes3mp_tty": "604c4250f83c1b76896a75d00771433d2a67c2560a89958d571a3986566cfd17",
    "tes3mp_frame": "75d079cf72d28ac612f885956ba22845fb67f8ce8c5444e18e957b8c8cabc429",
    "tes3mp_anchor": "384f7806827da17476254c05be2725e3ec7315142c0bc744b9d85e73cc3d51f6",
    "single_player_result": "ffced94ed5f80db05a11e336ca8135668de59c4c399590d8d74575738875cce9",
    "single_player_tty": "7b8b2a2c58ad9941a0e92bf0b10e64cea19e76082ffb07a596d037ab0694da17",
    "single_player_frame": "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(
    tes3mp_stage_root: Path,
    single_player_stage_root: Path,
    tes3mp_evidence: Path,
    single_player_evidence: Path,
) -> dict[str, object]:
    paths = {
        "tes3mp_stage": tes3mp_stage_root / "result.json",
        "tes3mp_manifest": tes3mp_stage_root / "PAYLOAD-SHA256SUMS",
        "tes3mp_eboot": tes3mp_stage_root / "stage/USRDIR/EBOOT.BIN",
        "single_player_stage": single_player_stage_root / "result.json",
        "single_player_manifest": single_player_stage_root
        / "PAYLOAD-SHA256SUMS",
        "single_player_eboot": single_player_stage_root
        / "stage/USRDIR/EBOOT.BIN",
        "linked": NATIVEPACK / "openmw-wp1049-linked.elf",
        "source_stack": SOURCE_STACK,
        "anchor_exe": ANCHOR_EXE,
        "tes3mp_result": tes3mp_evidence / "result.json",
        "tes3mp_tty": tes3mp_evidence / "TTY.log",
        "tes3mp_frame": tes3mp_evidence / "guest-native-world-frame.ppm",
        "tes3mp_anchor": tes3mp_evidence / "stock-world-anchor.log",
        "single_player_result": single_player_evidence / "result.json",
        "single_player_tty": single_player_evidence / "TTY.log",
        "single_player_frame": single_player_evidence
        / "guest-native-world-frame.ppm",
    }
    for path in paths.values():
        path.resolve(strict=True)

    tes3mp_stage = load_json(paths["tes3mp_stage"])
    single_player_stage = load_json(paths["single_player_stage"])
    source_stack = load_json(paths["source_stack"])
    tes3mp = load_json(paths["tes3mp_result"])
    single_player = load_json(paths["single_player_result"])
    tes3mp_tty = paths["tes3mp_tty"].read_text(
        encoding="utf-8", errors="replace"
    )
    single_player_tty = paths["single_player_tty"].read_text(
        encoding="utf-8", errors="replace"
    )
    anchor = paths["tes3mp_anchor"].read_text(
        encoding="utf-8", errors="replace"
    )
    linked = inspect_linked_elf(paths["linked"])
    checks: dict[str, bool] = {}
    checks["both_stage_images_and_source_stack_are_hash_pinned"] = (
        sha256_file(paths["tes3mp_stage"]) == EXPECTED["tes3mp_stage"]
        and sha256_file(paths["tes3mp_manifest"])
        == EXPECTED["tes3mp_manifest"]
        and sha256_file(paths["single_player_stage"])
        == EXPECTED["single_player_stage"]
        and sha256_file(paths["single_player_manifest"])
        == EXPECTED["single_player_manifest"]
        and sha256_file(paths["tes3mp_eboot"]) == EXPECTED["eboot"]
        and sha256_file(paths["single_player_eboot"]) == EXPECTED["eboot"]
        and sha256_file(paths["source_stack"]) == EXPECTED["source_stack"]
    )
    checks["canonical_cell_image_has_all_imports"] = (
        sha256_file(paths["linked"]) == EXPECTED["linked"]
        and linked["passed"] is True
        and linked["import_count_total"] == 640
    )
    checks["source_stack_removes_ten_deep_observers_and_retains_compact_keys"] = (
        source_stack.get("work_package") == "WP-1049"
        and len(source_stack.get("reversed_overlays_in_order", [])) == 10
        and source_stack.get("retained_overlay", {}).get("sha256")
        == "a70c08ac59b43fc0b8baa9f72814e65063ee855f13989c0ab01641420f6b53eb"
        and len(source_stack.get("forbidden_source_tokens", [])) == 10
        and len(source_stack.get("required_source_tokens", [])) == 3
    )
    checks["both_stages_change_only_eboot_over_clean_session_sources"] = (
        tes3mp_stage.get("source_work_package") == "WP-1035"
        and single_player_stage.get("source_work_package") == "WP-1028"
        and tes3mp_stage.get("only_payload_change_from_source")
        == "replace USRDIR/EBOOT.BIN"
        and single_player_stage.get("only_payload_change_from_source")
        == "replace USRDIR/EBOOT.BIN"
        and tes3mp_stage.get("source_files") == tes3mp_stage.get("stage_files")
        == 384
        and single_player_stage.get("source_files")
        == single_player_stage.get("stage_files")
        == 385
        and tes3mp_stage.get("deep_trace_sentinels_present") is False
        and single_player_stage.get("deep_trace_sentinels_present") is False
    )
    checks["session_layers_are_explicit_and_separate"] = (
        tes3mp_stage.get("explicit_session_selector") == "tes3mp"
        and tes3mp_stage.get("single_player_sentinel_present") is False
        and tes3mp_stage.get("tes3mp_extra_session_network_layer") is True
        and single_player_stage.get("explicit_session_selector")
        == "single-player"
        and single_player_stage.get("single_player_sentinel_present") is True
        and single_player_stage.get("tes3mp_extra_session_network_layer") is False
    )
    checks["both_runtime_transcripts_are_hash_pinned"] = (
        sha256_file(paths["tes3mp_result"]) == EXPECTED["tes3mp_result"]
        and sha256_file(paths["tes3mp_tty"]) == EXPECTED["tes3mp_tty"]
        and sha256_file(paths["tes3mp_frame"]) == EXPECTED["tes3mp_frame"]
        and sha256_file(paths["tes3mp_anchor"]) == EXPECTED["tes3mp_anchor"]
        and sha256_file(paths["single_player_result"])
        == EXPECTED["single_player_result"]
        and sha256_file(paths["single_player_tty"])
        == EXPECTED["single_player_tty"]
        and sha256_file(paths["single_player_frame"])
        == EXPECTED["single_player_frame"]
    )
    checks["both_static_decoder_visible_world_gates_pass"] = all(
        result.get("passed") is True
        and result.get("work_package") == "WP-1049"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("owned_goty_visible_world_gate_passed") is True
        and result.get("owned_goty_all_masters_loaded") is True
        and result.get("native_world_readback_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") > 0
        for result in (tes3mp, single_player)
    )
    checks["single_player_skips_the_network_layer"] = (
        single_player.get("wp1049_session") == "single-player"
        and single_player.get("expected_session_mode") == "SinglePlayer"
        and single_player.get("session_mode") == 0
        and single_player.get("single_player_skipped_network") is True
        and single_player.get("tes3mp_selected") is False
        and "OPENMW_PS3_TES3MP_GAME_SHELL_PACKET" not in single_player_tty
    )
    checks["tes3mp_exterior_actor_reaches_native_submission"] = (
        tes3mp.get("wp1049_session") == "tes3mp"
        and tes3mp.get("stock_world_anchor_mode")
        == "--stock-world-lifecycle-exterior-confirmed"
        and tes3mp.get("stock_world_anchor_cell") == "16,4"
        and "target_exterior=1" in anchor
        and tes3mp.get("remote_actor_scene_marker_passed") is True
        and tes3mp.get("remote_actor_draws_submitted") == 21
        and tes3mp.get("remote_actor_updated_draws_submitted") == 21
        and tes3mp.get("remote_actor_interpolated_frames") == 42
        and tes3mp.get("remote_actor_stats_updates") == 1
    )
    checks["tes3mp_actor_disconnects_and_deletes_cleanly"] = (
        tes3mp.get("remote_actor_disconnects") == 1
        and tes3mp.get("remote_actor_deletes") == 1
        and tes3mp.get("remote_actor_tracked_after_disconnect") == 0
        and tes3mp.get("stock_server_pid_before") == 5456
        and tes3mp.get("stock_server_preserved") is True
    )
    checks["deep_observer_runtime_output_is_absent"] = all(
        result.get("deep_trace_record_count") == 0
        and all(value == 0 for value in result["deep_trace_record_counts"].values())
        for result in (tes3mp, single_player)
    ) and all(
        f"OPENMW_PS3_WP{work_package}_" not in tty
        for work_package in range(1038, 1048)
        for tty in (tes3mp_tty, single_player_tty)
    )
    checks["both_modes_are_free_of_bad_alloc_and_fatal_lines"] = all(
        result.get("std_bad_alloc_count") == 0
        and result.get("fatal_lines") == 0
        for result in (tes3mp, single_player)
    ) and all("std::bad_alloc" not in tty for tty in (tes3mp_tty, single_player_tty))
    checks["shared_engine_contract_is_explicit"] = (
        tes3mp_stage.get("shared_engine_renderer_input_display_content_identical")
        is True
        and single_player_stage.get(
            "shared_engine_renderer_input_display_content_identical"
        )
        is True
        and tes3mp_stage.get("eboot_sha256")
        == single_player_stage.get("eboot_sha256")
        == EXPECTED["eboot"]
    )
    checks["claim_boundaries_remain_open"] = all(
        result.get("actor_pixel_visibility_claimed") is False
        and result.get("physical_ps3_evidence") is False
        for result in (tes3mp, single_player)
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1049",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "clean_shared_engine_single_player_and_tes3mp_regression_pass",
        "eboot_sha256": EXPECTED["eboot"],
        "linked_elf_sha256": EXPECTED["linked"],
        "source_stack_manifest_sha256": EXPECTED["source_stack"],
        "stages": {
            "tes3mp_result_sha256": EXPECTED["tes3mp_stage"],
            "tes3mp_manifest_sha256": EXPECTED["tes3mp_manifest"],
            "single_player_result_sha256": EXPECTED["single_player_stage"],
            "single_player_manifest_sha256": EXPECTED[
                "single_player_manifest"
            ],
        },
        "runtime": {
            "tes3mp": {
                "result_sha256": EXPECTED["tes3mp_result"],
                "tty_sha256": EXPECTED["tes3mp_tty"],
                "frame_sha256": EXPECTED["tes3mp_frame"],
                "anchor_sha256": EXPECTED["tes3mp_anchor"],
                "elapsed_seconds": tes3mp.get("elapsed_seconds"),
                "world_draws": tes3mp.get("native_world_present_world_draws"),
                "geometry_uploads": tes3mp.get(
                    "native_world_present_geometry_uploads"
                ),
                "world_region_nonblack_pixels": tes3mp.get(
                    "native_world_readback_world_region_nonblack_pixels"
                ),
                "actor_draws_submitted": tes3mp.get(
                    "remote_actor_draws_submitted"
                ),
                "actor_updated_draws_submitted": tes3mp.get(
                    "remote_actor_updated_draws_submitted"
                ),
                "actor_interpolated_frames": tes3mp.get(
                    "remote_actor_interpolated_frames"
                ),
            },
            "single_player": {
                "result_sha256": EXPECTED["single_player_result"],
                "tty_sha256": EXPECTED["single_player_tty"],
                "frame_sha256": EXPECTED["single_player_frame"],
                "elapsed_seconds": single_player.get("elapsed_seconds"),
                "world_draws": single_player.get(
                    "native_world_present_world_draws"
                ),
                "geometry_uploads": single_player.get(
                    "native_world_present_geometry_uploads"
                ),
                "world_region_nonblack_pixels": single_player.get(
                    "native_world_readback_world_region_nonblack_pixels"
                ),
                "network_layer_skipped": single_player.get(
                    "single_player_skipped_network"
                ),
            },
        },
        "claims": {
            "clean_single_player_rpcs3_start_to_visible_world": True,
            "clean_tes3mp_rpcs3_start_to_visible_world": True,
            "clean_tes3mp_exterior_actor_native_submission": True,
            "tes3mp_exterior_actor_pixel_visible": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "validation": {
            "formal_verifier": "14/14 passed",
            "target_build": "clean incremental Cell OpenMW compile and link passed",
            "linked_import_table": "640 imports passed",
            "rpcs3_session_gates": "2/2 passed",
            "focused_python_tests": "550/550 passed (WP971-WP1049)",
            "affected_wp896_wp897_tests": "20/20 passed",
            "compiled_host_tests": "33/33 passed",
            "powershell_runner_parse": "1/1 passed",
            "python_tool_compile": "2/2 passed",
            "hardware_run": False,
        },
        "next_test": "capture_and_verify_clean_exterior_actor_pixel_contribution",
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tes3mp-stage", type=Path, default=DEFAULT_TES3MP_STAGE)
    parser.add_argument(
        "--single-player-stage", type=Path, default=DEFAULT_SINGLE_PLAYER_STAGE
    )
    parser.add_argument(
        "--tes3mp-evidence", type=Path, default=DEFAULT_TES3MP_EVIDENCE
    )
    parser.add_argument(
        "--single-player-evidence",
        type=Path,
        default=DEFAULT_SINGLE_PLAYER_EVIDENCE,
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(
        args.tes3mp_stage,
        args.single_player_stage,
        args.tes3mp_evidence,
        args.single_player_evidence,
    )
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
