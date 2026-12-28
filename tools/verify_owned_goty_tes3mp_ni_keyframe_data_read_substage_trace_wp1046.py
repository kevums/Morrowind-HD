#!/usr/bin/env python3
"""Verify the accepted WP1046 NiKeyframeData::read substage trace."""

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
    "wp1046-owned-goty-tes3mp-ni-keyframe-data-read-substage-trace-rpcs3-v2"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1046-owned-goty-tes3mp-ni-keyframe-data-read-substage-trace-rpcs3-0002"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1046-ni-keyframe-data-read-substage-trace-nativepack-v2"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1046-ps3-ni-keyframe-data-read-substage-trace.patch"
)
EXPECTED = {
    "stage": "3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3",
    "manifest": "9257c29cfd3a04aa7d2513c80eeb9c16110fd88e55d21c2a320d368281bb857d",
    "source": "9d4e692aa394df7fbe9c9cbce1ef4a0e759f356e4eb2a58752bdb5013ea81bdb",
    "eboot": "ec9a28d38da3fc653e4460839be89b9213b3ad51818133c6a41a025ec6790f57",
    "linked": "14a45b5ccf5866264891158341f62daec17f261f85dc035692cfdebbb28cd6d9",
    "overlay": "5f86d1209ebabba7ad8b0d30f3aea6f6fe1fe00b0a8dc2772ec8a15cdd3e4e90",
    "result": "a318bacc447534c6150808ceb279cfc2fa9b7b2812a56eb49bef04bc2de14615",
    "tty": "5746e799e042830bc5c9c6f75e833053c6522459a3e917379db41b0da262d6ce",
    "frame": "9eacae1806ef4e3da26c849c42ab31507f9047e98225dcf72f906e7dcc22c81f",
}
RAW_ANCHOR = (
    "OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    "event=before layer=raw_storage_allocation "
)
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1046_NI_KEYFRAME_DATA_READ_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<stage>[a-z_]+) "
    r"index=(?P<index>\d+) memory_result=(?P<memory_result>-?\d+) "
    r"total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
EXPECTED_END = [
    "checkpoint:translations_read_before",
    "exception:translations_read_before",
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
            "index": int(match.group("index")),
            "memory_result": int(match.group("memory_result")),
            "total": int(match.group("total")),
            "available": int(match.group("available")),
            "exception": match.group("exception"),
        }
        for match in TRACE_PATTERN.finditer(text)
    ]


def sequence(records: list[dict[str, object]]) -> list[str]:
    return [f"{record['event']}:{record['stage']}" for record in records]


def ordered_checkpoints(records: list[dict[str, object]]) -> bool:
    checkpoints = [record for record in records if record["event"] == "checkpoint"]
    if not checkpoints or checkpoints[0]["stage"] != "read_begin":
        return False
    next_stages = {
        "read_begin": {"rotations_alloc_before"},
        "rotations_alloc_before": {"rotations_alloc_ready"},
        "rotations_alloc_ready": {"rotations_read_before"},
        "rotations_read_before": {"rotations_read_ready"},
        "rotations_read_ready": {
            "xyz_axis_order_before",
            "translations_alloc_before",
        },
        "xyz_axis_order_before": {"xyz_axis_order_ready"},
        "xyz_axis_order_ready": {"xyz_alloc_before"},
        "xyz_alloc_before": {"xyz_alloc_ready"},
        "xyz_alloc_ready": {"x_rotation_read_before"},
        "x_rotation_read_before": {"x_rotation_read_ready"},
        "x_rotation_read_ready": {"y_rotation_read_before"},
        "y_rotation_read_before": {"y_rotation_read_ready"},
        "y_rotation_read_ready": {"z_rotation_read_before"},
        "z_rotation_read_before": {"z_rotation_read_ready"},
        "z_rotation_read_ready": {"translations_alloc_before"},
        "translations_alloc_before": {"translations_alloc_ready"},
        "translations_alloc_ready": {"translations_read_before"},
        "translations_read_before": {"translations_read_ready"},
        "translations_read_ready": {"scales_alloc_before"},
        "scales_alloc_before": {"scales_alloc_ready"},
        "scales_alloc_ready": {"scales_read_before"},
        "scales_read_before": {"scales_read_ready"},
        "scales_read_ready": {"read_complete"},
    }
    if any(checkpoint["index"] != 95 for checkpoint in checkpoints):
        return False
    for previous, current in zip(checkpoints, checkpoints[1:]):
        if current["stage"] not in next_stages.get(str(previous["stage"]), set()):
            return False
    return True


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    paths = {
        "stage": stage_root / "result.json",
        "manifest": stage_root / "PAYLOAD-SHA256SUMS",
        "eboot": stage_root / "stage/USRDIR/EBOOT.BIN",
        "sentinel": stage_root
        / "stage/USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled",
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-native-world-frame.ppm",
        "anchor": evidence_dir / "stock-world-anchor.log",
        "linked": NATIVEPACK_ROOT / "openmw-wp1046-linked.elf",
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
    checks["stage_diff_is_only_eboot_and_wp1046_sentinel"] = (
        stage.get("source_work_package") == "WP-1045"
        and stage.get("source_result_sha256") == EXPECTED["source"]
        and stage.get("stage_files") == 393
        and stage.get("only_payload_changes_from_wp1045")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1046 image",
            "add USRDIR/openmw/wp1046-ni-keyframe-data-read-substage-trace.enabled",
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
        and result.get("native_world_present_geometry_uploads") == 342
        and result.get("native_world_readback_world_region_nonblack_pixels") == 2086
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
        and result.get("wp1044_diagnostic_gate_passed") is True
        and result.get("wp1045_diagnostic_gate_passed") is True
        and result.get("npc_animation_construction_throwing_layer")
        == "update_npc_base"
        and result.get("update_npc_base_throwing_substage")
        == "base_anim_source_before"
        and result.get("update_npc_base_exception") == "std::bad_alloc"
        and result.get("base_anim_source_throwing_substage")
        == "keyframe_get_before"
        and result.get("base_anim_source_unwind_marker") == "escaping"
        and result.get("keyframe_get_throwing_substage")
        == "reader_parse_before"
        and result.get("keyframe_get_unwind_marker") == "escaping"
    )
    checks["remote_trace_is_scoped_by_one_raw_allocation_anchor"] = (
        raw_anchor_count == 1
        and result.get("ni_keyframe_data_read_remote_scope_anchor_count") == 1
    )
    checks["ordered_trace_reaches_translation_key_map_read"] = (
        ordered_checkpoints(records)
        and sequence(records)[-2:] == EXPECTED_END
        and result.get("ni_keyframe_data_read_substage_ordered_path_passed") is True
        and result.get("ni_keyframe_data_read_substage_trace_record_count") == 9
    )
    checks["translation_key_map_read_is_exact_throwing_substage"] = (
        before.get("event") == "checkpoint"
        and before.get("stage") == "translations_read_before"
        and before.get("index") == 95
        and exception.get("event") == "exception"
        and exception.get("stage") == "translations_read_before"
        and exception.get("index") == 95
        and exception.get("exception") == "escaping"
        and result.get("ni_keyframe_data_read_throwing_substage")
        == "translations_read_before"
        and result.get("ni_keyframe_data_read_throwing_index") == 95
        and result.get("ni_keyframe_data_read_outer_exception") == "std::bad_alloc"
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 106496
        and exception.get("available") == 106496
        and all(record["memory_result"] == 0 for record in records)
    )
    checks["observer_uses_existing_checkpoints_without_deep_policy"] = (
        "Ps3Wp1046KeyframeDataReadTraceScope ps3TraceScope"
        in overlay
        and "std::uncaught_exceptions()" in overlay
        and 'filename.find("xbase_anim")' in overlay
        and "mRecordIndex == 95" in overlay
        and 'ps3TraceScope.checkpoint("translations_read_before")' in overlay
        and 'mTranslations->read(nif, false, "translations");' in overlay
        and result.get("behavior_changing_deep_telemetry_active") is False
        and result.get("production_policy_changed") is False
    )
    checks["diagnostic_pass_preserves_zero_submission_and_claim_boundaries"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1046_exterior_actor_render_gate_passed") is False
        and result.get("wp1046_diagnostic_gate_passed") is True
        and result.get("passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1046",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_translation_key_map_read_bad_alloc",
        "stage_result_sha256": sha256_file(paths["stage"]),
        "stage_manifest_sha256": sha256_file(paths["manifest"]),
        "eboot_sha256": sha256_file(paths["eboot"]),
        "linked_elf_sha256": sha256_file(paths["linked"]),
        "overlay_sha256": sha256_file(paths["overlay"]),
        "result_sha256": sha256_file(paths["result"]),
        "tty_sha256": sha256_file(paths["tty"]),
        "frame_sha256": sha256_file(paths["frame"]),
        "trace": {
            "trace_record_count": len(records),
            "remote_sequence_head": sequence(records)[:12],
            "remote_sequence_tail": sequence(records)[-12:],
            "throwing_substage": "translations_read_before",
            "throwing_index": 95,
            "resolved_operation": "Vector3KeyMap::read(nif, false, translations)",
            "outer_exception": "std::bad_alloc",
            "available_before_bytes": 106496,
            "available_at_exception_bytes": 106496,
            "available_delta_bytes": 0,
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_ni_keyframe_data_read_failure": True,
            "tes3mp_current_image_exterior_actor_translation_key_map_read_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_vector3_key_map_read_internal_boundary",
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
