#!/usr/bin/env python3
"""Verify the accepted WP1041 remote NpcAnimation construction-layer trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1041-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-v2"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1041-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-0003"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1041-npc-animation-construction-layer-trace-nativepack-v2"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1041-ps3-npc-animation-construction-layer-trace.patch"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "f41dd26886ef7911556c140ba8026f396f67dc472e4330202efcf6320ab560e6"
)
EXPECTED_SOURCE_RESULT_SHA256 = (
    "6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5"
)
EXPECTED_EBOOT_SHA256 = (
    "c826c935727ceaf3ae668b75f3e4dd26a08db92867aa926a66711765f929ecf8"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "44aadb14dcdc5a0954d209487d49514d5f7c7ed9acd20ab4b58473a5ae4fcdb5"
)
EXPECTED_OVERLAY_SHA256 = (
    "b63e1acb68795771ac4e6087895fa6894ab160f748f3d95cfb25b9264a6de509"
)
EXPECTED_RESULT_SHA256 = (
    "c48d2e8ab2b1672a890ad00a26bac0eaa3ecf3941b3609803686745d05226139"
)
EXPECTED_TTY_SHA256 = (
    "328b7e1377e6c3d9afe44395d663b331aedc155dc7364dea82962095d153536c"
)
EXPECTED_FRAME_SHA256 = (
    "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f"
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
EXPECTED_RENDERING_SEQUENCE = [
    "before:duplicate_guard",
    "before:corrected_model_lookup",
    "before:direct_node_rotation",
    "before:rendering_insertion",
    "exception:rendering_insertion",
]
EXPECTED_OBJECTS_SEQUENCE = [
    "before:insert_begin",
    "before:actor_mask",
    "before:type_branch",
    "before:npc_animation_construction",
    "exception:npc_animation_construction",
]
EXPECTED_CONSTRUCTION_SEQUENCE = [
    "before:raw_storage_allocation",
    "after:raw_storage_allocation",
    "before:placement_construction",
    "before:animation_member_initialization",
    "before:animation_body",
    "before:animation_time_sources",
    "before:light_list_callback",
    "complete:animation_base",
    "before:actor_member_initialization",
    "before:actor_animation_body",
    "before:container_store",
    "before:hidden_item_lights",
    "before:remove_effects",
    "complete:actor_animation_base",
    "before:npc_member_initialization",
    "before:npc_animation_body",
    "before:npc_record",
    "before:head_animation_time",
    "before:weapon_animation_time",
    "before:part_slots",
    "before:sound_slots",
    "before:update_npc_base",
    "exception:update_npc_base",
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
    sentinels = [
        stage_root / "stage/USRDIR/openmw/wp1038-scene-add-object-trace.enabled",
        stage_root
        / "stage/USRDIR/openmw/wp1039-rendering-insertion-substage-trace.enabled",
        stage_root
        / "stage/USRDIR/openmw/wp1040-objects-insert-npc-substage-trace.enabled",
        stage_root
        / "stage/USRDIR/openmw/wp1041-npc-animation-construction-layer-trace.enabled",
    ]
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    linked_elf_path = NATIVEPACK_ROOT / "openmw-wp1041-linked.elf"
    source_paths = [
        ROOT / "upstream/openmw/apps/openmw/mwrender/animation.cpp",
        ROOT / "upstream/openmw/apps/openmw/mwrender/actoranimation.cpp",
        ROOT / "upstream/openmw/apps/openmw/mwrender/npcanimation.cpp",
    ]
    for path in (
        stage_result_path,
        stage_manifest_path,
        eboot_path,
        *sentinels,
        result_path,
        tty_path,
        frame_path,
        anchor_path,
        linked_elf_path,
        OVERLAY,
        *source_paths,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(stage_result_path)
    result = read_json(result_path)
    tty = tty_path.read_text(encoding="utf-8-sig", errors="replace")
    anchor = anchor_path.read_text(encoding="utf-8-sig", errors="replace")
    overlay = OVERLAY.read_text(encoding="utf-8")
    source = "\n".join(path.read_text(encoding="utf-8") for path in source_paths)
    outer = records(OUTER_PATTERN, tty)
    rendering = records(RENDERING_PATTERN, tty)
    objects = records(OBJECTS_PATTERN, tty)
    all_construction = records(CONSTRUCTION_PATTERN, tty)
    remote_starts = [
        index
        for index, item in enumerate(all_construction)
        if item["event"] == "before" and item["stage"] == "raw_storage_allocation"
    ]
    construction = (
        all_construction[remote_starts[0] :] if len(remote_starts) == 1 else []
    )
    before_throw = construction[-2] if len(construction) >= 2 else {}
    exception = construction[-1] if construction else {}

    checks: dict[str, bool] = {}
    checks["exact_image_stage_and_overlay_are_hash_pinned"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and sha256_file(eboot_path) == EXPECTED_EBOOT_SHA256
        and sha256_file(linked_elf_path) == EXPECTED_LINKED_ELF_SHA256
        and sha256_file(OVERLAY) == EXPECTED_OVERLAY_SHA256
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
    )
    checks["stage_diff_is_only_eboot_and_wp1041_sentinel"] = (
        stage.get("source_work_package") == "WP-1040"
        and stage.get("stage_files") == 388
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1040")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1041 image",
            "add USRDIR/openmw/wp1041-npc-animation-construction-layer-trace.enabled",
        ]
        and stage.get("trace_target_requires_missing_content_file") is True
        and stage.get("placement_construction_only_when_trace_enabled") is True
        and stage.get("production_behavior_changed") is False
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 343
        and result.get("native_world_readback_world_region_nonblack_pixels") == 2069
        and sha256_file(frame_path) == EXPECTED_FRAME_SHA256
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
        and result.get("remote_actor_interpolated_frames") == 58
        and result.get("remote_actor_stats_updates") == 1
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
    )
    checks["three_outer_failure_boundaries_are_preserved"] = (
        sequence(outer) == ["before:rendering", "exception:rendering"]
        and sequence(rendering) == EXPECTED_RENDERING_SEQUENCE
        and sequence(objects) == EXPECTED_OBJECTS_SEQUENCE
        and all(items[-1].get("exception") == "std::bad_alloc" for items in (outer, rendering, objects))
    )
    checks["remote_scope_has_one_raw_allocation_start"] = (
        len(all_construction) == 83
        and len(remote_starts) == 1
        and remote_starts[0] == 60
        and len(construction) == 23
        and result.get("npc_animation_construction_remote_scope_passed") is True
        and result.get("npc_animation_construction_remote_scope_start_count") == 1
    )
    checks["raw_storage_allocation_completes"] = (
        sequence(construction)[:3]
        == [
            "before:raw_storage_allocation",
            "after:raw_storage_allocation",
            "before:placement_construction",
        ]
    )
    checks["animation_and_actor_animation_bases_complete"] = (
        "complete:animation_base" in sequence(construction)
        and "complete:actor_animation_base" in sequence(construction)
        and sequence(construction).index("complete:animation_base")
        < sequence(construction).index("complete:actor_animation_base")
    )
    checks["ordered_trace_identifies_update_npc_base"] = (
        sequence(construction) == EXPECTED_CONSTRUCTION_SEQUENCE
        and result.get("npc_animation_construction_layer_prefix_passed") is True
        and result.get("npc_animation_construction_throwing_layer")
        == "update_npc_base"
        and exception.get("exception") == "std::bad_alloc"
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before_throw.get("total") == 223346688
        and exception.get("total") == 223346688
        and before_throw.get("available") == 1941504
        and exception.get("available") == 1155072
        and int(before_throw.get("available", 0))
        - int(exception.get("available", 0))
        == 786432
        and all(
            item["memory_result"] == 0
            for item in outer + rendering + objects + construction
        )
    )
    checks["source_and_overlay_encode_proven_constructor_layers"] = (
        "updateNpcBase()" in source
        and "raw_storage_allocation" in overlay
        and "animation_member_initialization" in overlay
        and "actor_member_initialization" in overlay
        and "update_npc_base" in overlay
        and "!ptr.getCellRef().hasContentFile()" in overlay
    )
    checks["diagnostic_pass_preserves_zero_submission_and_claim_boundaries"] = (
        sha256_file(result_path) == EXPECTED_RESULT_SHA256
        and sha256_file(tty_path) == EXPECTED_TTY_SHA256
        and tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1041_exterior_actor_render_gate_passed") is False
        and result.get("passed") is True
        and result.get("wp1041_diagnostic_gate_passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1041",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_update_npc_base_bad_alloc",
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
            "unscoped_record_count": len(all_construction),
            "remote_scope_start_index": remote_starts[0] if remote_starts else -1,
            "remote_sequence": sequence(construction),
            "throwing_layer": "update_npc_base",
            "exception": "std::bad_alloc",
            "available_before_bytes": 1941504,
            "available_at_exception_bytes": 1155072,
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
            "tes3mp_current_image_exterior_actor_update_npc_base_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_ordered_update_npc_base_substages",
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
