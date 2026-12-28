#!/usr/bin/env python3
"""Verify the accepted WP1044 KeyframeManager::get substage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1044-owned-goty-tes3mp-keyframe-get-substage-trace-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1044-owned-goty-tes3mp-keyframe-get-substage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1044-keyframe-get-substage-trace-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1044-ps3-keyframe-get-substage-trace.patch"
)
EXPECTED = {
    "stage": "c9154bd24357e2ef4f80bf0a7aef035f81001ef1d153c44f85b21ded73730fdb",
    "manifest": "a3dbeef55d6fa3ce60d9f2d02a4f2d815eaddceda50a1910dd941c39a469c58b",
    "source": "c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4",
    "eboot": "64893740a99cceb31086b0dfba2126c71a03235123592c0c743615af78b665e1",
    "linked": "426c18d95fafd7b57546f2a89bdd90dc94f6c2b439a34c0c82fff04c889b6fa3",
    "overlay": "e7ddc4d7cb8c0c2fea219cf498c06a2236595f789ab64990ed8b89c7db791fb7",
    "result": "0a5ee67528a6c26f5501a77963266dc45de5576f34a5582cfc22716b3d096ec4",
    "tty": "227c12b9dbe57adfa00953084a4ad2c9a47a7709c53f987aaa1959eb272c2c5d",
    "frame": "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f",
}
RAW_ANCHOR = (
    "OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    "event=before layer=raw_storage_allocation "
)
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1044_KEYFRAME_GET_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
EXPECTED_SEQUENCE = [
    "checkpoint:get_begin",
    "checkpoint:cache_miss",
    "checkpoint:holder_alloc_before",
    "checkpoint:holder_alloc_ready",
    "checkpoint:nif_file_alloc_before",
    "checkpoint:nif_file_alloc_ready",
    "checkpoint:reader_construct_before",
    "checkpoint:reader_construct_ready",
    "checkpoint:vfs_stream_before",
    "checkpoint:vfs_stream_ready",
    "checkpoint:reader_parse_before",
    "exception:reader_parse_before",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parse_records(text: str) -> list[dict[str, object]]:
    return [
        {
            "event": match.group("event"),
            "stage": match.group("stage"),
            "memory_result": int(match.group("memory_result")),
            "total": int(match.group("total")),
            "available": int(match.group("available")),
            "exception": match.group("exception"),
        }
        for match in TRACE_PATTERN.finditer(text)
    ]


def sequence(records: list[dict[str, object]]) -> list[str]:
    return [f"{record['event']}:{record['stage']}" for record in records]


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    paths = {
        "stage": stage_root / "result.json",
        "manifest": stage_root / "PAYLOAD-SHA256SUMS",
        "eboot": stage_root / "stage/USRDIR/EBOOT.BIN",
        "sentinel": stage_root
        / "stage/USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled",
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-native-world-frame.ppm",
        "anchor": evidence_dir / "stock-world-anchor.log",
        "linked": NATIVEPACK_ROOT / "openmw-wp1044-linked.elf",
        "overlay": OVERLAY,
    }
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(paths["stage"])
    result = read_json(paths["result"])
    tty = paths["tty"].read_text(encoding="utf-8-sig", errors="replace")
    anchor = paths["anchor"].read_text(encoding="utf-8-sig", errors="replace")
    overlay = paths["overlay"].read_text(encoding="utf-8")
    linked = inspect_linked_elf(paths["linked"])
    raw_anchor_count = tty.count(RAW_ANCHOR)
    remote_text = tty[tty.index(RAW_ANCHOR) :] if raw_anchor_count == 1 else ""
    records = parse_records(remote_text)
    before = records[-2] if len(records) >= 2 else {}
    exception = records[-1] if records else {}

    checks: dict[str, bool] = {}
    checks["exact_stage_image_overlay_and_evidence_are_hash_pinned"] = (
        sha256_file(paths["stage"]) == EXPECTED["stage"]
        and sha256_file(paths["manifest"]) == EXPECTED["manifest"]
        and sha256_file(paths["eboot"]) == EXPECTED["eboot"]
        and sha256_file(paths["linked"]) == EXPECTED["linked"]
        and sha256_file(paths["overlay"]) == EXPECTED["overlay"]
        and sha256_file(paths["result"]) == EXPECTED["result"]
        and sha256_file(paths["tty"]) == EXPECTED["tty"]
        and sha256_file(paths["frame"]) == EXPECTED["frame"]
    )
    checks["stage_diff_is_only_eboot_and_wp1044_sentinel"] = (
        stage.get("source_work_package") == "WP-1043"
        and stage.get("source_result_sha256") == EXPECTED["source"]
        and stage.get("stage_files") == 391
        and stage.get("only_payload_changes_from_wp1043")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1044 image",
            "add USRDIR/openmw/wp1044-keyframe-get-substage-trace.enabled",
        ]
        and stage.get("production_behavior_changed") is False
    )
    checks["canonical_cell_image_has_all_imports"] = (
        linked.get("passed") is True
        and linked.get("import_count_total") == 640
        and stage.get("linked_elf_import_count") == 640
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 336
        and result.get("native_world_readback_world_region_nonblack_pixels") == 2069
    )
    checks["settled_exterior_peer_handshake_passes"] = (
        result.get("stock_world_anchor_cell") == "16,4"
        and result.get("stock_world_anchor_startup_delay_ms") == 165000
        and "connected=1 preinit=1 request=1 response=1 status=ready" in anchor
        and "OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=1" in anchor
    )
    checks["actor_network_and_engine_lifecycle_passes"] = (
        result.get("remote_actor_scene_marker_passed") is True
        and result.get("remote_actor_update_marker_passed") is True
        and result.get("remote_actor_disconnect_marker_passed") is True
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
    )
    checks["inherited_failure_boundaries_are_preserved"] = (
        result.get("wp1041_diagnostic_gate_passed") is True
        and result.get("wp1042_diagnostic_gate_passed") is True
        and result.get("wp1043_diagnostic_gate_passed") is True
        and result.get("npc_animation_construction_throwing_layer")
        == "update_npc_base"
        and result.get("update_npc_base_throwing_substage")
        == "base_anim_source_before"
        and result.get("update_npc_base_exception") == "std::bad_alloc"
        and result.get("base_anim_source_throwing_substage")
        == "keyframe_get_before"
        and result.get("base_anim_source_unwind_marker") == "escaping"
    )
    checks["remote_trace_is_scoped_by_one_raw_allocation_anchor"] = (
        raw_anchor_count == 1
        and result.get("keyframe_get_remote_scope_anchor_count") == 1
    )
    checks["ordered_trace_reaches_nif_reader_parse"] = (
        sequence(records) == EXPECTED_SEQUENCE
        and result.get("keyframe_get_substage_ordered_path_passed") is True
        and result.get("keyframe_get_substage_trace_record_count") == 12
    )
    checks["reader_parse_is_exact_throwing_substage"] = (
        before.get("event") == "checkpoint"
        and before.get("stage") == "reader_parse_before"
        and exception.get("event") == "exception"
        and exception.get("stage") == "reader_parse_before"
        and exception.get("exception") == "escaping"
        and result.get("keyframe_get_throwing_substage")
        == "reader_parse_before"
        and result.get("keyframe_get_parent_throwing_substage")
        == "keyframe_get_before"
        and result.get("keyframe_get_outer_exception") == "std::bad_alloc"
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 4694016
        and exception.get("available") == 4694016
        and all(record["memory_result"] == 0 for record in records)
    )
    checks["observer_uses_existing_checkpoints_without_deep_policy"] = (
        "Ps3Wp1044KeyframeGetTraceScope traceScope(trace);"
        in overlay
        and "std::uncaught_exceptions()" in overlay
        and 'name.value().find("xbase_anim")' in overlay
        and "OPENMW_PS3_DEEP_MEMORY_TELEMETRY" in overlay
        and result.get("behavior_changing_deep_telemetry_active") is False
        and result.get("production_policy_changed") is False
    )
    checks["diagnostic_pass_preserves_zero_submission_and_claim_boundaries"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1044_exterior_actor_render_gate_passed") is False
        and result.get("wp1044_diagnostic_gate_passed") is True
        and result.get("passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1044",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_nif_reader_parse_bad_alloc",
        "stage_result_sha256": sha256_file(paths["stage"]),
        "stage_manifest_sha256": sha256_file(paths["manifest"]),
        "eboot_sha256": sha256_file(paths["eboot"]),
        "linked_elf_sha256": sha256_file(paths["linked"]),
        "overlay_sha256": sha256_file(paths["overlay"]),
        "result_sha256": sha256_file(paths["result"]),
        "tty_sha256": sha256_file(paths["tty"]),
        "frame_sha256": sha256_file(paths["frame"]),
        "trace": {
            "remote_sequence": sequence(records),
            "throwing_substage": "reader_parse_before",
            "resolved_operation": "Nif::Reader::parse(vfs_stream)",
            "outer_exception": "std::bad_alloc",
            "available_before_bytes": 4694016,
            "available_at_exception_bytes": 4694016,
            "available_delta_bytes": 0,
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_nif_reader_parse_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_nif_reader_parse_internal_boundary",
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-root", type=Path, default=DEFAULT_STAGE_ROOT)
    parser.add_argument("--evidence-dir", type=Path, default=DEFAULT_EVIDENCE_DIR)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.stage_root, args.evidence_dir)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
