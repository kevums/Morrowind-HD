#!/usr/bin/env python3
"""Verify the WP1040 settled-exterior Objects::insertNPC substage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1040-owned-goty-tes3mp-objects-insert-npc-substage-trace-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1040-owned-goty-tes3mp-objects-insert-npc-substage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1040-objects-insert-npc-substage-trace-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1040-ps3-objects-insert-npc-substage-trace.patch"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "3f8056843d66e7b875e8f6f8a4d5736c2960e830fe56ccb3e7c6763ff8725e8b"
)
EXPECTED_SOURCE_RESULT_SHA256 = (
    "3d81e743d2c5295c20eb9ce3355cf210bd860a3bed0d728f52d2ebaf71dd9c8d"
)
EXPECTED_EBOOT_SHA256 = (
    "97da14fc084c8ab05994f40fea08b4282a9206999cab6e00ac3733f83a2d6f67"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "efb263d096cc3cc2ae92f03af16d825ebd881b5e4901337d75ae71ea6eea0ac5"
)
EXPECTED_OVERLAY_SHA256 = (
    "3cabd5880377a8de4bb3c16343407055bcac2c5a110f64c3a7b7d522b7b609ed"
)
EXPECTED_RESULT_SHA256 = (
    "fc9a177a7a10da9998d79c9b88b6c0a710bbccdfaf4669d8590f1b50105b3a9c"
)
EXPECTED_TTY_SHA256 = (
    "698ef78955b0b9e785f844e8feb65744d762f3b7556c2f4b8ea1f20b8d3024d6"
)
EXPECTED_FRAME_SHA256 = (
    "f559cad4f3b914b00ff6e32a6ba491b28a1d9b5b9eac62d842790ee2b338c55c"
)
OUTER_PATTERN = re.compile(
    r"OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) stage=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
RENDERING_PATTERN = re.compile(
    r"OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<substage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
OBJECTS_PATTERN = re.compile(
    r"OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<substage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(
    pattern: re.Pattern[str], text: str, stage_key: str
) -> list[dict[str, object]]:
    return [
        {
            "event": match.group("event"),
            "stage": match.group(stage_key),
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
        / "stage/USRDIR/openmw/"
        "wp1039-rendering-insertion-substage-trace.enabled",
        stage_root
        / "stage/USRDIR/openmw/"
        "wp1040-objects-insert-npc-substage-trace.enabled",
    ]
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    linked_elf_path = NATIVEPACK_ROOT / "openmw-wp1040-linked.elf"
    objects_source = ROOT / "upstream/openmw/apps/openmw/mwrender/objects.cpp"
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
        objects_source,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(stage_result_path)
    result = read_json(result_path)
    tty = tty_path.read_text(encoding="utf-8-sig", errors="replace")
    anchor = anchor_path.read_text(encoding="utf-8-sig", errors="replace")
    overlay = OVERLAY.read_text(encoding="utf-8")
    objects_source_text = objects_source.read_text(encoding="utf-8")
    outer = records(OUTER_PATTERN, tty, "stage")
    rendering = records(RENDERING_PATTERN, tty, "substage")
    objects = records(OBJECTS_PATTERN, tty, "substage")
    before = objects[-2] if len(objects) >= 2 else {}
    exception = objects[-1] if objects else {}

    checks: dict[str, bool] = {}
    checks["exact_image_stage_and_overlay_are_hash_pinned"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and sha256_file(eboot_path) == EXPECTED_EBOOT_SHA256
        and sha256_file(linked_elf_path) == EXPECTED_LINKED_ELF_SHA256
        and sha256_file(OVERLAY) == EXPECTED_OVERLAY_SHA256
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
    )
    checks["stage_diff_is_only_eboot_and_wp1040_sentinel"] = (
        stage.get("source_work_package") == "WP-1039"
        and stage.get("stage_files") == 387
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1039")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1040 image",
            "add USRDIR/openmw/wp1040-objects-insert-npc-substage-trace.enabled",
        ]
        and stage.get("diagnostic_trace_only") is True
        and stage.get("production_behavior_changed") is False
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 346
        and result.get("native_world_readback_world_region_nonblack_pixels")
        == 1856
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
        and result.get("remote_actor_interpolated_frames") == 80
        and result.get("remote_actor_stats_updates") == 1
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
    )
    checks["outer_rendering_trace_is_preserved"] = (
        sequence(outer) == ["before:rendering", "exception:rendering"]
        and outer[-1].get("exception") == "std::bad_alloc"
        and result.get("outer_scene_add_object_trace_passed") is True
    )
    checks["rendering_insertion_trace_is_preserved"] = (
        sequence(rendering) == EXPECTED_RENDERING_SEQUENCE
        and rendering[-1].get("exception") == "std::bad_alloc"
        and result.get("rendering_insertion_substage_trace_passed") is True
    )
    checks["ordered_objects_trace_identifies_npc_animation_new_expression"] = (
        sequence(objects) == EXPECTED_OBJECTS_SEQUENCE
        and exception.get("exception") == "std::bad_alloc"
        and result.get("objects_insert_npc_throwing_substage")
        == "npc_animation_construction"
        and result.get("objects_insert_npc_substage_identified") is True
    )
    checks["earlier_insert_steps_finish_and_later_steps_do_not_start"] = (
        "before:actor_mask" in sequence(objects)
        and "before:type_branch" in sequence(objects)
        and not any(
            item["stage"]
            in {
                "object_map_insertion",
                "inventory_listener",
                "container_listener",
            }
            for item in objects
        )
    )
    checks["memory_boundary_is_exact_and_syscall_succeeds"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 3645440
        and exception.get("available") == 2859008
        and int(before.get("available", 0))
        - int(exception.get("available", 0))
        == 786432
        and all(item["memory_result"] == 0 for item in outer + rendering + objects)
    )
    checks["source_and_overlay_encode_the_proven_call_boundary"] = (
        "new NpcAnimation(" in objects_source_text
        and "substage = \"npc_animation_construction\";" in overlay
        and "substage = \"object_map_insertion\";" in overlay
        and "OPENMW_PS3_WP1040_OBJECTS_INSERT_NPC_SUBSTAGE" in overlay
    )
    checks["failure_and_zero_native_submission_align"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1040_exterior_actor_render_gate_passed") is False
    )
    checks["diagnostic_pass_preserves_server_and_claim_boundaries"] = (
        sha256_file(result_path) == EXPECTED_RESULT_SHA256
        and sha256_file(tty_path) == EXPECTED_TTY_SHA256
        and result.get("passed") is True
        and result.get("wp1040_diagnostic_gate_passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1040",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_npc_animation_new_expression_bad_alloc",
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
            "outer_sequence": sequence(outer),
            "rendering_insertion_sequence": sequence(rendering),
            "objects_insert_npc_sequence": sequence(objects),
            "throwing_substage": "npc_animation_construction",
            "exception": "std::bad_alloc",
            "available_before_bytes": 3645440,
            "available_at_exception_bytes": 2859008,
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
            "tes3mp_current_image_exterior_actor_npc_animation_new_expression_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_npc_animation_allocation_and_constructor_layers",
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
