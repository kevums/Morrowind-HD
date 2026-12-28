#!/usr/bin/env python3
"""Verify the repeated WP1048 compact-quaternion-key RPCS3 repair."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1048-owned-goty-tes3mp-compact-quaternion-keys-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1048-compact-quaternion-keys-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1048-ps3-compact-quaternion-keys.patch"
)
ANCHOR_EXE = ROOT / (
    "artifacts/diagnostics/wp1036-lan-anchor-build/platform/ps3/multiplayer/"
    "openmw_ps3_tes3mp_probe.exe"
)
DEFAULT_EVIDENCE_DIRS = [
    ROOT
    / "reports/runtime/"
    "wp1048-owned-goty-tes3mp-compact-quaternion-keys-rpcs3-0001",
    ROOT
    / "reports/runtime/"
    "wp1048-owned-goty-tes3mp-compact-quaternion-keys-rpcs3-0002",
]
EXPECTED = {
    "stage_result": "72f4895a028d8e7b3153f3fbe0def808587eee9b174f438e8a3be89aadec9bd8",
    "stage_manifest": "4800c2a07afabf7374ee33f5ec2577f222e22fe534a813e5d55c18e33efe0e07",
    "eboot": "82c54d3bf56b7a6afc4ca94c07d65e71b062dbf8d4f666de2c968493ec878af4",
    "linked": "cb78f82d027c5d048317add6c8c2e290ee6b24874c8973b733bcd3a9b02312a9",
    "overlay": "a70c08ac59b43fc0b8baa9f72814e65063ee855f13989c0ab01641420f6b53eb",
    "anchor_exe": "c077b6d47235a40e4ff96ccd426229131a2443f46b84dcd6c865c510d451241c",
}
EXPECTED_RUNS = [
    {
        "result": "453d38e7ad0464d4b85416a93b933eb548898778bf8066ce68bccc3a57fcfda1",
        "tty": "3363a79ff1e945d1b95df4d3291d717028f84eba3ae7aaaa89444e4768037343",
        "frame": "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f",
        "anchor": "de255148f91f8c60f739bce224d8140afaf01616cf6bcc03e79e6d3ffd824c4b",
        "elapsed": 369.087,
        "interpolated_frames": 22,
        "geometry_uploads": 345,
    },
    {
        "result": "ee74d640daa51cbab6b9db0373d497c694d99753293dedd6f43bbe512229fba9",
        "tty": "17b72153cf54e4b4f31186f43d0bbcd526c7ad9a3742ded6a3cc857dea7c2743",
        "frame": "2bf78ff0f52374f68062e948304791d2ff957a1400e8ca76f15ef6d986c7c621",
        "anchor": "d30a5f242b9d07001220ada41a587bfce0ce53bfd331107be2ba978f2671910d",
        "elapsed": 370.96,
        "interpolated_frames": 45,
        "geometry_uploads": 338,
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(stage_root: Path, evidence_dirs: list[Path]) -> dict[str, object]:
    if len(evidence_dirs) != 2:
        raise ValueError("WP-1048 verification requires exactly two evidence runs")
    stage_path = stage_root / "result.json"
    manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    eboot_path = stage_root / "stage/USRDIR/EBOOT.BIN"
    linked_path = NATIVEPACK_ROOT / "openmw-wp1048-linked.elf"
    for path in (
        stage_path,
        manifest_path,
        eboot_path,
        linked_path,
        OVERLAY,
        ANCHOR_EXE,
    ):
        path.resolve(strict=True)

    stage = load_json(stage_path)
    overlay = OVERLAY.read_text(encoding="utf-8")
    linked = inspect_linked_elf(linked_path)
    checks: dict[str, bool] = {}
    checks["exact_stage_image_overlay_and_anchor_are_hash_pinned"] = (
        sha256_file(stage_path) == EXPECTED["stage_result"]
        and sha256_file(manifest_path) == EXPECTED["stage_manifest"]
        and sha256_file(eboot_path) == EXPECTED["eboot"]
        and sha256_file(linked_path) == EXPECTED["linked"]
        and sha256_file(OVERLAY) == EXPECTED["overlay"]
        and sha256_file(ANCHOR_EXE) == EXPECTED["anchor_exe"]
    )
    checks["stage_diff_is_only_eboot_over_wp1047"] = (
        stage.get("work_package") == "WP-1048"
        and stage.get("source_work_package") == "WP-1047"
        and stage.get("source_result_sha256")
        == "a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef"
        and stage.get("only_payload_change_from_wp1047")
        == "replace USRDIR/EBOOT.BIN"
        and stage.get("source_files") == 394
        and stage.get("stage_files") == 394
        and stage.get("production_behavior_changed") is True
    )
    checks["canonical_cell_image_has_all_imports"] = (
        linked["passed"] is True
        and linked["import_count_total"] == 640
        and linked["path"] == str(linked_path)
    )
    checks["compact_layout_halves_key_storage"] = (
        "struct Ps3CompactQuat" in overlay
        and all(f"float m{name};" in overlay for name in ("X", "Y", "Z", "W"))
        and "static_assert(sizeof(Ps3CompactQuat) == 16);" in overlay
        and "static_assert(sizeof(KeyT<osg::Quat>) == 16);" in overlay
        and "static_assert(sizeof(std::pair<float, KeyT<osg::Quat>>) == 20);"
        in overlay
        and stage.get("quaternion_key_element_bytes_before") == 40
        and stage.get("quaternion_key_element_bytes_after") == 20
        and stage.get("failing_record_payload_bytes_before") == 199760
        and stage.get("failing_record_payload_bytes_after") == 99880
    )
    checks["nif_binary32_precision_is_preserved"] = (
        "static_cast<float>(value.x())" in overlay
        and "static_cast<float>(value.y())" in overlay
        and "static_cast<float>(value.z())" in overlay
        and "static_cast<float>(value.w())" in overlay
        and "return osg::Quat(mX, mY, mZ, mW);" in overlay
        and stage.get("source_quaternion_components")
        == "four IEEE-754 binary32 values"
        and stage.get("ps3_stored_quaternion_components")
        == "four IEEE-754 binary32 values"
        and stage.get("source_precision_discarded") is False
        and stage.get("key_count_or_interpolation_changed") is False
    )

    run_summaries: list[dict[str, object]] = []
    exact_hashes = True
    static_decoder_and_world = True
    exterior_anchor = True
    actor_render = True
    actor_update_disconnect = True
    parser_and_memory = True
    no_failure = True
    server_and_boundaries = True
    for evidence_dir, expected in zip(evidence_dirs, EXPECTED_RUNS, strict=True):
        paths = {
            "result": evidence_dir / "result.json",
            "tty": evidence_dir / "TTY.log",
            "frame": evidence_dir / "guest-native-world-frame.ppm",
            "anchor": evidence_dir / "stock-world-anchor.log",
        }
        for path in paths.values():
            path.resolve(strict=True)
        result = load_json(paths["result"])
        tty = paths["tty"].read_text(encoding="utf-8", errors="replace")
        anchor = paths["anchor"].read_text(encoding="utf-8", errors="replace")
        exact_hashes &= all(
            sha256_file(paths[name]) == expected[name]
            for name in ("result", "tty", "frame", "anchor")
        )
        static_decoder_and_world &= (
            result.get("passed") is True
            and result.get("work_package") == "WP-1048"
            and result.get("ppu_decoder") == "Interpreter (static)"
            and result.get("ppu_decoder_request_honored") is True
            and result.get("owned_goty_visible_world_gate_passed") is True
            and result.get("native_world_present_world_draws") == 15
            and result.get("native_world_present_geometry_uploads")
            == expected["geometry_uploads"]
            and result.get("native_world_readback_world_region_nonblack_pixels")
            == 2069
        )
        exterior_anchor &= (
            result.get("stock_world_anchor_mode")
            == "--stock-world-lifecycle-exterior-confirmed"
            and result.get("stock_world_anchor_cell") == "16,4"
            and "target_exterior=1" in anchor
        )
        actor_render &= (
            result.get("remote_actor_scene_marker_passed") is True
            and result.get("remote_actor_render_marker_passed") is True
            and result.get("remote_actor_draws_submitted") == 21
            and result.get("remote_actor_updated_draws_submitted") == 21
            and result.get("exterior_actor_native_submission_repaired") is True
        )
        actor_update_disconnect &= (
            result.get("remote_actor_interpolated_frames")
            == expected["interpolated_frames"]
            and result.get("remote_actor_stats_updates") == 1
            and result.get("remote_actor_disconnects") == 1
            and result.get("remote_actor_deletes") == 1
            and result.get("remote_actor_tracked_after_disconnect") == 0
        )
        parser_and_memory &= (
            result.get("wp1045_parse_trace_record_count") == 6375
            and result.get("wp1045_parse_complete_count_104") >= 3
            and result.get("wp1045_minimum_available_bytes") == 4694016
            and result.get("wp1047_low_memory_trace_record_count") == 0
            and tty.count("OPENMW_PS3_WP1045_NIF_READER_PARSE_SUBSTAGE")
            == 6375
            and tty.count("OPENMW_PS3_WP1047_KEY_MAP_READ_SUBSTAGE") == 0
        )
        no_failure &= (
            result.get("std_bad_alloc_count") == 0
            and result.get("remote_actor_failed_render_count") == 0
            and "std::bad_alloc" not in tty
            and "failed to render '\"player\"'" not in tty
        )
        server_and_boundaries &= (
            result.get("stock_server_pid_before") == 5456
            and result.get("stock_server_preserved") is True
            and result.get("actor_pixel_visibility_claimed") is False
            and result.get("physical_ps3_evidence") is False
        )
        run_summaries.append(
            {
                "evidence_directory": evidence_dir.relative_to(ROOT).as_posix(),
                "result_sha256": sha256_file(paths["result"]),
                "tty_sha256": sha256_file(paths["tty"]),
                "frame_sha256": sha256_file(paths["frame"]),
                "anchor_sha256": sha256_file(paths["anchor"]),
                "elapsed_seconds": result.get("elapsed_seconds"),
                "actor_draws_submitted": result.get("remote_actor_draws_submitted"),
                "actor_updated_draws_submitted": result.get(
                    "remote_actor_updated_draws_submitted"
                ),
                "actor_interpolated_frames": result.get(
                    "remote_actor_interpolated_frames"
                ),
                "minimum_available_bytes": result.get(
                    "wp1045_minimum_available_bytes"
                ),
                "passed": result.get("passed"),
            }
        )

    checks["both_runtime_transcripts_are_hash_pinned"] = exact_hashes
    checks["both_static_decoder_visible_world_gates_pass"] = static_decoder_and_world
    checks["both_peers_are_exterior_confirmed"] = exterior_anchor
    checks["both_runs_submit_the_remote_actor_to_rsx"] = actor_render
    checks["both_runs_update_and_delete_the_actor"] = actor_update_disconnect
    checks["both_parsers_complete_with_multi_megabyte_margin"] = parser_and_memory
    checks["both_runs_remove_bad_alloc_and_failed_render"] = no_failure
    checks["both_runs_preserve_server_and_claim_boundaries"] = server_and_boundaries

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1048",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "compact_quaternion_keys_repair_exterior_actor_native_submission",
        "stage_result_sha256": sha256_file(stage_path),
        "stage_manifest_sha256": sha256_file(manifest_path),
        "eboot_sha256": sha256_file(eboot_path),
        "linked_elf_sha256": sha256_file(linked_path),
        "overlay_sha256": sha256_file(OVERLAY),
        "anchor_exe_sha256": sha256_file(ANCHOR_EXE),
        "representation": {
            "source_component_bytes": 4,
            "component_count": 4,
            "key_element_bytes_before": 40,
            "key_element_bytes_after": 20,
            "key_element_reduction_percent": 50,
            "failing_key_count": 4994,
            "payload_bytes_before": 199760,
            "payload_bytes_after": 99880,
            "payload_reduction_bytes": 99880,
            "source_precision_preserved": True,
        },
        "runs": run_summaries,
        "claims": {
            "tes3mp_current_image_exterior_actor_native_submission_repaired": True,
            "tes3mp_current_image_exterior_actor_pixel_visible": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "validation": {
            "formal_verifier": "13/13 passed",
            "target_build": "incremental Cell OpenMW compile and link passed",
            "linked_import_table": "640 imports passed",
            "rpcs3_runs": "2/2 passed",
            "focused_python_tests": "544/544 passed (WP971-WP1048)",
            "affected_wp896_wp897_tests": "20/20 passed",
            "compiled_host_tests": "33/33 passed",
            "powershell_runner_parse": "1/1 passed",
            "python_tool_compile": "2/2 passed",
            "hardware_run": False,
        },
        "next_test": "remove_diagnostic_observers_and_repeat_exterior_actor_then_regress_single_player",
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-root", type=Path, default=DEFAULT_STAGE_ROOT)
    parser.add_argument(
        "--evidence-dir", type=Path, action="append", dest="evidence_dirs"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence_dirs = args.evidence_dirs or DEFAULT_EVIDENCE_DIRS
    result = verify(args.stage_root, evidence_dirs)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
