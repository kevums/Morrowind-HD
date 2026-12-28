#!/usr/bin/env python3
"""Verify the accepted WP1043 base animation-source substage trace."""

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
    "wp1043-owned-goty-tes3mp-base-anim-source-substage-trace-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1043-owned-goty-tes3mp-base-anim-source-substage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1043-base-anim-source-substage-trace-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1043-ps3-base-anim-source-substage-trace.patch"
)
EXPECTED = {
    "stage": "c5df5086a318e2113a10492cbc9361d02cc9d38f158e8cd76809bac6501239d4",
    "manifest": "87e8b3a9a42f77028a20fcace2e9bb40491459966953e217bcae303fa7d51da9",
    "source": "9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88",
    "eboot": "47d661fd7f541043f405f0baf075e8d1d694e14a3181895af3233dd3a23ef809",
    "linked": "32d56d8b24f5c944df2b14bf6e50c099faf67b0d06e8535663e70dd4757e4c29",
    "overlay": "5aa06b3d4b80bd81a9279c0671824098d00ecaa922401b10a70c813f71640994",
    "result": "ba6c114ae69bbd26cac663913c2752d3e480ff3208dbd556e2a3a4d04b4c3eb7",
    "tty": "78f73628f6738b6882d34ecfc738bdbf63d3e6edc5b322590fa36bf85c14de7e",
    "frame": "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f",
}
RAW_ANCHOR = (
    "OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    "event=before layer=raw_storage_allocation "
)
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1043_BASE_ANIM_SOURCE_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
EXPECTED_SEQUENCE = [
    "checkpoint:add_source_begin",
    "checkpoint:keyframe_path_ready",
    "checkpoint:single_source_before",
    "checkpoint:single_begin",
    "checkpoint:vfs_exists_ready",
    "checkpoint:anim_source_alloc_before",
    "checkpoint:anim_source_alloc_ready",
    "checkpoint:keyframe_get_before",
    "exception:keyframe_get_before",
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
        / "stage/USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled",
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-native-world-frame.ppm",
        "anchor": evidence_dir / "stock-world-anchor.log",
        "linked": NATIVEPACK_ROOT / "openmw-wp1043-linked.elf",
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
    checks["stage_diff_is_only_eboot_and_wp1043_sentinel"] = (
        stage.get("source_work_package") == "WP-1042"
        and stage.get("source_result_sha256") == EXPECTED["source"]
        and stage.get("stage_files") == 390
        and stage.get("only_payload_changes_from_wp1042")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1043 image",
            "add USRDIR/openmw/wp1043-base-anim-source-substage-trace.enabled",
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
        and result.get("native_world_present_geometry_uploads") == 343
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
        and result.get("npc_animation_construction_throwing_layer")
        == "update_npc_base"
        and result.get("update_npc_base_throwing_substage")
        == "base_anim_source_before"
        and result.get("update_npc_base_exception") == "std::bad_alloc"
    )
    checks["remote_trace_is_scoped_by_one_raw_allocation_anchor"] = (
        raw_anchor_count == 1
        and result.get("base_anim_source_remote_scope_anchor_count") == 1
    )
    checks["ordered_trace_reaches_keyframe_manager_get"] = (
        sequence(records) == EXPECTED_SEQUENCE
        and result.get("base_anim_source_substage_ordered_path_passed") is True
        and result.get("base_anim_source_substage_trace_record_count") == 9
    )
    checks["keyframe_get_is_exact_throwing_substage"] = (
        before.get("event") == "checkpoint"
        and before.get("stage") == "keyframe_get_before"
        and exception.get("event") == "exception"
        and exception.get("stage") == "keyframe_get_before"
        and exception.get("exception") == "escaping"
        and result.get("base_anim_source_throwing_substage")
        == "keyframe_get_before"
        and result.get("base_anim_source_outer_exception") == "std::bad_alloc"
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 4694016
        and exception.get("available") == 3907584
        and all(record["memory_result"] == 0 for record in records)
    )
    checks["observer_uses_existing_checkpoints_without_deep_policy"] = (
        "Ps3Wp1043BaseAnimSourceTraceScope traceScope(reportPs3Substages);"
        in overlay
        and "std::uncaught_exceptions()" in overlay
        and "sPs3Wp1042UpdateNpcBaseTraceActive" in overlay
        and result.get("behavior_changing_deep_telemetry_active") is False
        and result.get("production_policy_changed") is False
    )
    checks["diagnostic_pass_preserves_zero_submission_and_claim_boundaries"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1043_exterior_actor_render_gate_passed") is False
        and result.get("wp1043_diagnostic_gate_passed") is True
        and result.get("passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1043",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_keyframe_manager_get_bad_alloc",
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
            "throwing_substage": "keyframe_get_before",
            "resolved_operation": "KeyframeManager::get(base_kf_path)",
            "outer_exception": "std::bad_alloc",
            "available_before_bytes": 4694016,
            "available_at_exception_bytes": 3907584,
            "available_delta_bytes": -786432,
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_keyframe_get_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_keyframe_manager_get_internal_boundary",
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
