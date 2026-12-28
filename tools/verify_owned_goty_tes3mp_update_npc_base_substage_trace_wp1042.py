#!/usr/bin/env python3
"""Verify the accepted WP1042 remote updateNpcBase substage trace."""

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
    "wp1042-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-v2"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1042-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1042-update-npc-base-substage-trace-nativepack-v2"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1042-ps3-update-npc-base-substage-trace.patch"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "9c2603091bd0a2fddc8e704117ebdcbc2cc43fd5b97ffb0015be1df3fc20cb88"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "dcaadb3b1b122afbc041840c8e176d0f39ea36a47176fd60382ff79f208ba5c3"
)
EXPECTED_SOURCE_RESULT_SHA256 = (
    "b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067"
)
EXPECTED_EBOOT_SHA256 = (
    "f0943b1cf8f3e60edcc3dfbe1603b6373d66848717fbc833b6d1dd7668645978"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "de58d9a3acb455d0875a1411e18ea67340583ef67acc283adc9a60a9cff7be73"
)
EXPECTED_OVERLAY_SHA256 = (
    "5ae46d8a19479c390c5e2c3cce20293745620d4674feb6ba8cc05b7ee855734a"
)
EXPECTED_RESULT_SHA256 = (
    "ad071d7a9d74ec0340c05cfd4a1108b6615ebad993150f7ddc2e74bede2ce768"
)
EXPECTED_TTY_SHA256 = (
    "174cf6e18e6a0ffc9cb2951a6d7796a222556816e906efee26c0b894617b799c"
)
EXPECTED_FRAME_SHA256 = (
    "af3b549016b008f0b926acf57069d824a76d1706e4dc34a39622ff53573fa395"
)

TRACE_SUFFIX = (
    r"event=(?P<event>[a-z_]+) {stage_name}=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
OUTER_PATTERN = re.compile(
    r"OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player "
    + TRACE_SUFFIX.format(stage_name="stage")
)
RENDERING_PATTERN = re.compile(
    r"OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player "
    + TRACE_SUFFIX.format(stage_name="substage")
)
OBJECTS_PATTERN = re.compile(
    r"OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE schema=1 ref=player "
    + TRACE_SUFFIX.format(stage_name="substage")
)
CONSTRUCTION_PATTERN = re.compile(
    r"OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    + TRACE_SUFFIX.format(stage_name="layer")
)
SUBSTAGE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1042_UPDATE_NPC_BASE_SUBSTAGE schema=1 ref=player "
    + TRACE_SUFFIX.format(stage_name="substage")
)
RAW_ANCHOR = (
    "OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    "event=before layer=raw_storage_allocation "
)
EXPECTED_SUBSTAGE_SEQUENCE = [
    "checkpoint:update_npc_base_begin",
    "checkpoint:anim_sources_cleared",
    "checkpoint:parts_removed",
    "checkpoint:actor_records_ready",
    "checkpoint:head_hair_paths_ready",
    "checkpoint:vampire_head_before",
    "checkpoint:vampire_head_ready",
    "checkpoint:default_skeleton_path_before",
    "checkpoint:default_skeleton_path_ready",
    "checkpoint:custom_model_path_ready",
    "checkpoint:object_root_before",
    "checkpoint:object_root_ready",
    "checkpoint:update_parts_before",
    "checkpoint:update_parts_ready",
    "checkpoint:base_anim_source_before",
    "exception:base_anim_source_before",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(pattern: re.Pattern[str], text: str) -> list[dict[str, object]]:
    return [
        {
            "event": match.group("event"),
            "stage": match.group("stage"),
            "memory_result": int(match.group("memory_result")),
            "total": int(match.group("total")),
            "available": int(match.group("available")),
            "exception": match.group("exception"),
        }
        for match in pattern.finditer(text)
    ]


def sequence(items: list[dict[str, object]]) -> list[str]:
    return [f"{item['event']}:{item['stage']}" for item in items]


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_root / "result.json"
    stage_manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    eboot_path = stage_root / "stage/USRDIR/EBOOT.BIN"
    sentinel_path = stage_root / (
        "stage/USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled"
    )
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    linked_elf_path = NATIVEPACK_ROOT / "openmw-wp1042-linked.elf"
    for path in (
        stage_result_path,
        stage_manifest_path,
        eboot_path,
        sentinel_path,
        result_path,
        tty_path,
        frame_path,
        anchor_path,
        linked_elf_path,
        OVERLAY,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(stage_result_path)
    result = read_json(result_path)
    tty = tty_path.read_text(encoding="utf-8-sig", errors="replace")
    anchor = anchor_path.read_text(encoding="utf-8-sig", errors="replace")
    overlay = OVERLAY.read_text(encoding="utf-8")
    linked = inspect_linked_elf(linked_elf_path)
    outer = records(OUTER_PATTERN, tty)
    rendering = records(RENDERING_PATTERN, tty)
    objects = records(OBJECTS_PATTERN, tty)
    construction = records(CONSTRUCTION_PATTERN, tty)
    raw_anchor_count = tty.count(RAW_ANCHOR)
    remote_text = tty[tty.index(RAW_ANCHOR) :] if raw_anchor_count == 1 else ""
    substages = records(SUBSTAGE_PATTERN, remote_text)
    before_throw = substages[-2] if len(substages) >= 2 else {}
    exception = substages[-1] if substages else {}

    checks: dict[str, bool] = {}
    checks["exact_image_stage_overlay_and_evidence_are_hash_pinned"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and sha256_file(eboot_path) == EXPECTED_EBOOT_SHA256
        and sha256_file(linked_elf_path) == EXPECTED_LINKED_ELF_SHA256
        and sha256_file(OVERLAY) == EXPECTED_OVERLAY_SHA256
        and sha256_file(result_path) == EXPECTED_RESULT_SHA256
        and sha256_file(tty_path) == EXPECTED_TTY_SHA256
        and sha256_file(frame_path) == EXPECTED_FRAME_SHA256
    )
    checks["stage_diff_is_only_eboot_and_wp1042_sentinel"] = (
        stage.get("source_work_package") == "WP-1041"
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
        and stage.get("stage_files") == 389
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1041")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1042 image",
            "add USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled",
        ]
        and stage.get("production_behavior_changed") is False
    )
    checks["canonical_cell_image_has_all_imports"] = (
        linked.get("passed") is True
        and linked.get("import_count_total") == 640
        and stage.get("linked_elf_import_count") == 640
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 346
        and result.get("native_world_readback_world_region_nonblack_pixels")
        == 14797
    )
    checks["settled_exterior_peer_handshake_passes"] = (
        result.get("stock_world_anchor_cell") == "16,4"
        and result.get("stock_world_anchor_startup_delay_ms") == 165000
        and "startup_delay_ms=165000" in anchor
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
    checks["three_outer_failure_boundaries_are_preserved"] = (
        sequence(outer) == ["before:rendering", "exception:rendering"]
        and sequence(rendering)
        == [
            "before:duplicate_guard",
            "before:corrected_model_lookup",
            "before:direct_node_rotation",
            "before:rendering_insertion",
            "exception:rendering_insertion",
        ]
        and sequence(objects)
        == [
            "before:insert_begin",
            "before:actor_mask",
            "before:type_branch",
            "before:npc_animation_construction",
            "exception:npc_animation_construction",
        ]
    )
    checks["remote_trace_is_scoped_by_one_raw_allocation_anchor"] = (
        raw_anchor_count == 1
        and result.get("update_npc_base_remote_scope_anchor_count") == 1
        and any(
            item["event"] == "before"
            and item["stage"] == "raw_storage_allocation"
            for item in construction
        )
    )
    checks["ordered_substage_trace_reaches_base_animation_source"] = (
        sequence(substages) == EXPECTED_SUBSTAGE_SEQUENCE
        and result.get("update_npc_base_substage_ordered_path_passed") is True
        and result.get("update_npc_base_substage_trace_record_count") == 16
    )
    checks["base_animation_source_is_exact_throwing_substage"] = (
        before_throw.get("event") == "checkpoint"
        and before_throw.get("stage") == "base_anim_source_before"
        and exception.get("event") == "exception"
        and exception.get("stage") == "base_anim_source_before"
        and exception.get("exception") == "std::bad_alloc"
        and result.get("update_npc_base_throwing_substage")
        == "base_anim_source_before"
        and result.get("update_npc_base_substage_identified") is True
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before_throw.get("total") == 223346688
        and exception.get("total") == 223346688
        and before_throw.get("available") == 4694016
        and exception.get("available") == 3907584
        and int(exception.get("available", 0))
        - int(before_throw.get("available", 0))
        == -786432
        and all(item["memory_result"] == 0 for item in substages)
    )
    checks["overlay_observes_existing_checkpoints_without_deep_policy"] = (
        "sPs3Wp1042UpdateNpcBaseTraceActive = true" in overlay
        and "reportPs3Wp1042UpdateNpcBaseCheckpoint(stage);" in overlay
        and "Ps3Wp1042UpdateNpcBaseTraceScope traceScope;" in overlay
        and "sPs3NpcRebuildTelemetryActive = true" not in overlay.split(
            "Ps3Wp1042UpdateNpcBaseTraceScope traceScope;", 1
        )[1]
        and result.get("behavior_changing_deep_telemetry_active") is False
        and result.get("production_policy_changed") is False
    )
    checks["diagnostic_pass_preserves_zero_submission_and_claim_boundaries"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1042_exterior_actor_render_gate_passed") is False
        and result.get("wp1042_diagnostic_gate_passed") is True
        and result.get("passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1042",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_base_anim_source_bad_alloc",
        "stage_result_sha256": sha256_file(stage_result_path),
        "stage_manifest_sha256": sha256_file(stage_manifest_path),
        "eboot_sha256": sha256_file(eboot_path),
        "linked_elf_sha256": sha256_file(linked_elf_path),
        "overlay_sha256": sha256_file(OVERLAY),
        "result_sha256": sha256_file(result_path),
        "tty_sha256": sha256_file(tty_path),
        "frame_sha256": sha256_file(frame_path),
        "decoder": result["ppu_decoder"],
        "trace": {
            "remote_scope_anchor_count": raw_anchor_count,
            "remote_sequence": sequence(substages),
            "throwing_substage": "base_anim_source_before",
            "resolved_operation": "NpcAnimation::addAnimSource(base, smodel, false)",
            "exception": "std::bad_alloc",
            "available_before_bytes": 4694016,
            "available_at_exception_bytes": 3907584,
            "available_delta_bytes": -786432,
        },
        "actor": {
            "guid": result["remote_actor_guid"],
            "created": True,
            "updated": True,
            "removed": True,
            "initial_native_submission": False,
            "updated_native_submission": False,
        },
        "server": {
            "pid": result["stock_server_pid_before"],
            "preserved": result["stock_server_preserved"],
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_base_animation_source_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_base_animation_source_internal_load_boundary",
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
