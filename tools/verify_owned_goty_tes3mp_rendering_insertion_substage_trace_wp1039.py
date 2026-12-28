#!/usr/bin/env python3
"""Verify the WP1039 settled-exterior rendering-insertion substage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1039-owned-goty-tes3mp-rendering-insertion-substage-trace-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1039-owned-goty-tes3mp-rendering-insertion-substage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1039-rendering-insertion-substage-trace-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1039-ps3-rendering-insertion-substage-trace.patch"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "3d81e743d2c5295c20eb9ce3355cf210bd860a3bed0d728f52d2ebaf71dd9c8d"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "3c79800d193a8848b5e27b189f97d12c40506aa68045c1bfdf3c28687599ffc0"
)
EXPECTED_SOURCE_RESULT_SHA256 = (
    "278ce390c5a66659118254abf251e50e5d04f9875106ceec6242defd41f021ac"
)
EXPECTED_EBOOT_SHA256 = (
    "fd466ce2e0b081c0011b55646f70cbc405ca298e06920601976bb72625fb60ce"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "d932578fa0e42660af15afb9e7e1b73d223f07606e8fffa01eba05bbdadf079a"
)
EXPECTED_OVERLAY_SHA256 = (
    "bfa7ef3dbc5ec7e42ade54fd2cc08a9ffccc04093efbf2e19e9393dac328d07e"
)
EXPECTED_RESULT_SHA256 = (
    "a93502d9387b2ecee7890af6042e2dbbe691337de472bf2399bd92ab970b32dc"
)
EXPECTED_TTY_SHA256 = (
    "0cf0c56e6e50f518f850d0f92abe9a247e26ab42b2d1f9b5e32ca21eb68343fd"
)
EXPECTED_FRAME_SHA256 = (
    "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f"
)
OUTER_PATTERN = re.compile(
    r"OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) stage=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
SUBSTAGE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1039_RENDERING_INSERTION_SUBSTAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<substage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
EXPECTED_SUBSTAGE_SEQUENCE = [
    "before:duplicate_guard",
    "before:corrected_model_lookup",
    "before:direct_node_rotation",
    "before:rendering_insertion",
    "exception:rendering_insertion",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def records(pattern: re.Pattern[str], text: str, stage_key: str) -> list[dict[str, object]]:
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


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_root / "result.json"
    stage_manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    eboot_path = stage_root / "stage/USRDIR/EBOOT.BIN"
    outer_sentinel = (
        stage_root
        / "stage/USRDIR/openmw/wp1038-scene-add-object-trace.enabled"
    )
    substage_sentinel = (
        stage_root
        / "stage/USRDIR/openmw/"
        "wp1039-rendering-insertion-substage-trace.enabled"
    )
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    linked_elf_path = NATIVEPACK_ROOT / "openmw-wp1039-linked.elf"
    remote_players_source = (
        ROOT / "platform/ps3/multiplayer/OpenMwTes3mpRemotePlayers.cpp"
    )
    manual_ref_source = ROOT / "upstream/openmw/apps/openmw/mwworld/manualref.cpp"
    cell_ref_source = ROOT / "upstream/openmw/components/esm3/cellref.cpp"
    form_id_source = ROOT / "upstream/openmw/components/esm/formid.hpp"
    npc_source = ROOT / "upstream/openmw/apps/openmw/mwclass/npc.cpp"
    objects_source = ROOT / "upstream/openmw/apps/openmw/mwrender/objects.cpp"
    for path in (
        stage_result_path,
        stage_manifest_path,
        eboot_path,
        outer_sentinel,
        substage_sentinel,
        result_path,
        tty_path,
        frame_path,
        anchor_path,
        linked_elf_path,
        OVERLAY,
        remote_players_source,
        manual_ref_source,
        cell_ref_source,
        form_id_source,
        npc_source,
        objects_source,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(stage_result_path)
    result = read_json(result_path)
    tty = tty_path.read_text(encoding="utf-8-sig", errors="replace")
    anchor = anchor_path.read_text(encoding="utf-8-sig", errors="replace")
    outer = records(OUTER_PATTERN, tty, "stage")
    inner = records(SUBSTAGE_PATTERN, tty, "substage")
    outer_sequence = [f"{item['event']}:{item['stage']}" for item in outer]
    inner_sequence = [f"{item['event']}:{item['stage']}" for item in inner]
    before = inner[-2] if len(inner) >= 2 else {}
    exception = inner[-1] if inner else {}
    remote_players = remote_players_source.read_text(encoding="utf-8")
    manual_ref = manual_ref_source.read_text(encoding="utf-8")
    cell_ref = cell_ref_source.read_text(encoding="utf-8")
    form_id = form_id_source.read_text(encoding="utf-8")
    npc = npc_source.read_text(encoding="utf-8")
    objects = objects_source.read_text(encoding="utf-8")

    checks: dict[str, bool] = {}
    checks["exact_substage_image_and_stage_are_hash_pinned"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and sha256_file(eboot_path) == EXPECTED_EBOOT_SHA256
        and sha256_file(linked_elf_path) == EXPECTED_LINKED_ELF_SHA256
        and sha256_file(OVERLAY) == EXPECTED_OVERLAY_SHA256
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
        and stage.get("diagnostic_trace_only") is True
        and stage.get("production_behavior_changed") is False
    )
    checks["stage_diff_is_only_eboot_and_substage_sentinel"] = (
        stage.get("stage_files") == 386
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1038")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1039 image",
            "add USRDIR/openmw/wp1039-rendering-insertion-substage-trace.enabled",
        ]
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 341
        and result.get("native_world_readback_world_region_nonblack_pixels")
        == 2069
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
        and result.get("remote_actor_interpolated_frames") == 71
        and result.get("remote_actor_stats_updates") == 1
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
    )
    checks["outer_trace_repeats_rendering_stage_failure"] = (
        outer_sequence == ["before:rendering", "exception:rendering"]
        and outer[-1].get("exception") == "std::bad_alloc"
        and result.get("outer_scene_add_object_trace_passed") is True
    )
    checks["ordered_substage_trace_identifies_rendering_insertion"] = (
        inner_sequence == EXPECTED_SUBSTAGE_SEQUENCE
        and exception.get("exception") == "std::bad_alloc"
        and result.get("rendering_insertion_throwing_substage")
        == "rendering_insertion"
        and result.get("rendering_insertion_substage_identified") is True
    )
    checks["model_and_rotation_finish_but_later_substages_do_not_start"] = (
        "before:corrected_model_lookup" in inner_sequence
        and "before:direct_node_rotation" in inner_sequence
        and not any(
            item["stage"]
            in {
                "node_rotation",
                "mechanics_registration",
                "ripple_emitter",
                "looping_particles",
                "physics_object_insertion",
                "shipwreck_collision_report",
                "lua_notification",
            }
            for item in inner
        )
    )
    checks["memory_boundary_repeats_exactly"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 4300800
        and exception.get("available") == 3514368
        and int(before.get("available", 0))
        - int(exception.get("available", 0))
        == 786432
    )
    checks["manual_remote_ref_selects_insert_object_rendering_branch"] = (
        "MWWorld::ManualRef reference(world.getStore(), entry.recordId, 1);"
        in remote_players
        and "cellRef.blank();" in manual_ref
        and "mRefNum = RefNum{};" in cell_ref
        and "int32_t mContentFile = -1;" in form_id
        and "constexpr bool hasContentFile() const { return mContentFile >= 0; }"
        in form_id
    )
    checks["npc_route_enters_objects_insert_npc"] = (
        "renderingInterface.getObjects().insertNPC(ptr);" in npc
        and "void Objects::insertNPC(const MWWorld::Ptr& ptr)" in objects
        and "new NpcAnimation(" in objects
    )
    checks["failure_and_zero_native_submission_align"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1039_exterior_actor_render_gate_passed") is False
    )
    checks["diagnostic_pass_preserves_server_and_claim_boundaries"] = (
        sha256_file(result_path) == EXPECTED_RESULT_SHA256
        and sha256_file(tty_path) == EXPECTED_TTY_SHA256
        and result.get("passed") is True
        and result.get("wp1039_diagnostic_gate_passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1039",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_insert_object_rendering_bad_alloc",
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
            "outer_sequence": outer_sequence,
            "substage_sequence": inner_sequence,
            "throwing_substage": "rendering_insertion",
            "resolved_call": "Npc::insertObjectRendering -> Objects::insertNPC",
            "exception": "std::bad_alloc",
            "available_before_bytes": 4300800,
            "available_at_exception_bytes": 3514368,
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
            "tes3mp_current_image_exterior_actor_insert_object_rendering_failure": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_objects_insert_npc_substage",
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
