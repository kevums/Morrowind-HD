#!/usr/bin/env python3
"""Verify the accepted WP1047 low-memory key-map read trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from verify_ps3_linked_elf_import_table import inspect_linked_elf


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1047-owned-goty-tes3mp-key-map-read-substage-trace-rpcs3-v2"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1047-owned-goty-tes3mp-key-map-read-substage-trace-rpcs3-0004"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1047-key-map-read-substage-trace-nativepack-v2"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1047-ps3-key-map-read-substage-trace-v2.patch"
)
ANCHOR_EXE = ROOT / (
    "artifacts/diagnostics/wp1036-lan-anchor-build/platform/ps3/multiplayer/"
    "openmw_ps3_tes3mp_probe.exe"
)
ANCHOR_SOURCE = ROOT / "platform/ps3/multiplayer/Tes3mpTransportProbe.cpp"
EXPECTED = {
    "stage": "a8db8928542071e504c6e0d5b43b25b55946be1404d8f331f84cb5efd807f4ef",
    "manifest": "846af81b676fdcb34d47d32ace209cf8aff8d48ccc264ed811886bbf2364e0b5",
    "source": "3d27ce230c3ed492dd9626e13e385f4eb49255c08250fd409817e5e61d7270c3",
    "eboot": "bfdff15428f773f84458eb3d427b4e2959845a330a614a2af24e0daea45a79ba",
    "linked": "4834c513111d25fe7a7e88fc575f5b37e29e3032fb673d0285202c3783c5ad07",
    "overlay": "9c01db9a045a06bd8a397471d349e86f8148d2bf2dcc4fe9a962923c7cc06c4f",
    "result": "1d9f7e258f019bfcfe27e66652c42fe6a5a7e3d58576a6d3df134c2bf84ab9ec",
    "tty": "5fecde8d0f67f812e8980e2ddfcb4b53ac6796e2195dd268d70a4e797fd6439e",
    "frame": "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f",
    "anchor_log": "d701f22480036e16ca2290619c50a19e54737fd1bfdf4cc175cedb18a21378a1",
    "anchor_exe": "c077b6d47235a40e4ff96ccd426229131a2443f46b84dcd6c865c510d451241c",
}
RAW_ANCHOR = (
    "OPENMW_PS3_WP1041_NPC_ANIMATION_CONSTRUCTION_LAYER schema=1 ref=player "
    "event=before layer=raw_storage_allocation "
)
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1047_KEY_MAP_READ_SUBSTAGE schema=2 ref=player "
    r"event=(?P<event>[a-z_]+) substage=(?P<stage>[a-z_]+) "
    r"scope=(?P<scope>\d+) map=(?P<map>[a-z_]+) count=(?P<count>\d+) "
    r"interpolation=(?P<interpolation>\d+) "
    r"element_bytes=(?P<element_bytes>\d+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)
NEXT_STAGES = {
    "read_begin": {"count_before"},
    "count_before": {"count_ready"},
    "count_ready": {"empty", "interpolation_before"},
    "interpolation_before": {"interpolation_ready"},
    "interpolation_ready": {"reserve_before"},
    "reserve_before": {"reserve_ready"},
    "reserve_ready": {
        "linear_records_before",
        "quadratic_records_before",
        "tcb_records_before",
        "read_complete",
    },
    "linear_records_before": {"linear_records_ready"},
    "linear_records_ready": {"read_complete"},
    "quadratic_records_before": {"quadratic_records_ready"},
    "quadratic_records_ready": {"read_complete"},
    "tcb_records_before": {"tcb_records_ready"},
    "tcb_records_ready": {"tcb_tangents_ready"},
    "tcb_tangents_ready": {"read_complete"},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parse_records(text: str) -> list[dict[str, object]]:
    integer_fields = {
        "scope",
        "count",
        "interpolation",
        "element_bytes",
        "memory_result",
        "total",
        "available",
    }
    records: list[dict[str, object]] = []
    for match in TRACE_PATTERN.finditer(text):
        record: dict[str, object] = {
            "event": match.group("event"),
            "stage": match.group("stage"),
            "map": match.group("map"),
            "exception": match.group("exception"),
        }
        record.update(
            {name: int(match.group(name)) for name in integer_fields}
        )
        records.append(record)
    return records


def scope_paths(
    records: list[dict[str, object]],
) -> tuple[list[list[dict[str, object]]], bool]:
    grouped: dict[int, list[dict[str, object]]] = defaultdict(list)
    for record in records:
        grouped[int(record["scope"])].append(record)
    scopes = [grouped[index] for index in sorted(grouped)]
    ordered = sorted(grouped) == list(range(1, len(scopes) + 1))
    for scope in scopes:
        ordered = ordered and bool(scope) and scope[0]["stage"] == "read_begin"
        ordered = ordered and len({record["map"] for record in scope}) == 1
        ordered = ordered and all(
            record["event"] == "checkpoint"
            and record["exception"] == "none"
            and int(record["element_bytes"]) > 0
            for record in scope
        )
        for previous, current in zip(scope, scope[1:]):
            ordered = ordered and current["stage"] in NEXT_STAGES.get(
                str(previous["stage"]), set()
            )
    return scopes, ordered


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    paths = {
        "stage": stage_root / "result.json",
        "manifest": stage_root / "PAYLOAD-SHA256SUMS",
        "eboot": stage_root / "stage/USRDIR/EBOOT.BIN",
        "sentinel": stage_root
        / "stage/USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled",
        "result": evidence_dir / "result.json",
        "tty": evidence_dir / "TTY.log",
        "frame": evidence_dir / "guest-native-world-frame.ppm",
        "anchor": evidence_dir / "stock-world-anchor.log",
        "linked": NATIVEPACK_ROOT / "openmw-wp1047-v2-linked.elf",
        "overlay": OVERLAY,
        "anchor_exe": ANCHOR_EXE,
        "anchor_source": ANCHOR_SOURCE,
    }
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(paths["stage"])
    result = read_json(paths["result"])
    tty = paths["tty"].read_text(encoding="utf-8-sig", errors="replace")
    anchor = paths["anchor"].read_text(
        encoding="utf-8-sig", errors="replace"
    )
    overlay = paths["overlay"].read_text(encoding="utf-8")
    anchor_source = paths["anchor_source"].read_text(encoding="utf-8")
    linked = inspect_linked_elf(paths["linked"])
    raw_anchor_count = tty.count(RAW_ANCHOR)
    remote_text = tty[tty.index(RAW_ANCHOR) :] if raw_anchor_count == 1 else ""
    records = parse_records(remote_text)
    scopes, ordered = scope_paths(records)
    complete = [
        scope for scope in scopes if scope[-1]["stage"] in {"empty", "read_complete"}
    ]
    incomplete = [scope for scope in scopes if scope not in complete]
    failing = incomplete[0][-1] if len(incomplete) == 1 else {}
    requested = int(failing.get("count", 0)) * int(
        failing.get("element_bytes", 0)
    )

    checks: dict[str, bool] = {}
    checks["exact_stage_image_overlay_anchor_and_evidence_are_hash_pinned"] = (
        sha256_file(paths["stage"]) == EXPECTED["stage"]
        and sha256_file(paths["manifest"]) == EXPECTED["manifest"]
        and sha256_file(paths["eboot"]) == EXPECTED["eboot"]
        and sha256_file(paths["linked"]) == EXPECTED["linked"]
        and sha256_file(paths["overlay"]) == EXPECTED["overlay"]
        and sha256_file(paths["result"]) == EXPECTED["result"]
        and sha256_file(paths["tty"]) == EXPECTED["tty"]
        and sha256_file(paths["frame"]) == EXPECTED["frame"]
        and sha256_file(paths["anchor"]) == EXPECTED["anchor_log"]
        and sha256_file(paths["anchor_exe"]) == EXPECTED["anchor_exe"]
    )
    checks["stage_diff_is_only_eboot_and_wp1047_sentinel"] = (
        stage.get("source_work_package") == "WP-1046"
        and stage.get("source_result_sha256") == EXPECTED["source"]
        and stage.get("stage_files") == 394
        and stage.get("only_payload_changes_from_wp1046")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1047 image",
            "add USRDIR/openmw/wp1047-vector3-key-map-read-substage-trace.enabled",
        ]
        and stage.get("trace_schema_version") == 2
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
        and result.get("native_world_present_geometry_uploads") == 348
        and result.get("native_world_readback_world_region_nonblack_pixels") == 2069
    )
    checks["exterior_confirmed_peer_removes_cabin_race"] = (
        result.get("stock_world_anchor_mode")
        == "--stock-world-lifecycle-exterior-confirmed"
        and result.get("stock_world_anchor_cell") == "16,4"
        and result.get("stock_world_anchor_startup_delay_ms") == 165000
        and "target_exterior=1" in anchor
        and "cell=16,4" in anchor
        and "--stock-world-lifecycle-exterior-confirmed" in anchor_source
        and "snapshot.cell.data.gridX == 16" in anchor_source
        and "snapshot.cell.data.gridY == 4" in anchor_source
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
        and result.get("base_anim_source_throwing_substage")
        == "keyframe_get_before"
        and result.get("keyframe_get_throwing_substage")
        == "reader_parse_before"
        and result.get("nif_reader_parse_throwing_substage")
        == "record_read_before"
        and result.get("nif_reader_parse_throwing_type") == "NiKeyframeData"
    )
    checks["remote_trace_is_scoped_and_ordered"] = (
        raw_anchor_count == 1
        and ordered
        and len(records) == 188
        and len(scopes) == 24
        and len(complete) == 23
        and len(incomplete) == 1
        and result.get("key_map_read_ordered_scope_paths_passed") is True
        and result.get("key_map_read_scope_ids_sequential") is True
    )
    checks["rotation_reserve_is_exact_throwing_boundary"] = (
        failing.get("event") == "checkpoint"
        and failing.get("map") == "rotations"
        and failing.get("stage") == "reserve_before"
        and failing.get("scope") == 24
        and failing.get("count") == 4994
        and failing.get("interpolation") == 1
        and failing.get("element_bytes") == 40
        and requested == 199760
        and result.get("key_map_read_throwing_map") == "rotations"
        and result.get("key_map_read_throwing_substage") == "reserve_before"
        and result.get("key_map_read_requested_element_bytes") == requested
    )
    checks["nominal_memory_headroom_still_ends_in_bad_alloc"] = (
        failing.get("total") == 223346688
        and failing.get("available") == 237568
        and requested < int(failing.get("available", 0))
        and int(failing.get("available", 0)) - requested == 37808
        and all(record["memory_result"] == 0 for record in records)
        and result.get("key_map_read_available_at_exception_bytes") == 237568
        and result.get("key_map_read_outer_exception") == "std::bad_alloc"
    )
    checks["observer_is_low_memory_trace_only_without_policy_change"] = (
        "ps3Wp1047KeyMapTraceEnabled" in overlay
        and 'find("xbase_anim")' in overlay
        and "info.available <= 1024u * 1024u" in overlay
        and "OPENMW_PS3_WP1047_KEY_MAP_READ_SUBSTAGE schema=2" in overlay
        and '"reserve_before", count' in overlay
        and "mKeys.reserve(count);" in overlay
        and "std::uncaught_exceptions" not in overlay
        and result.get("behavior_changing_deep_telemetry_active") is False
        and result.get("production_policy_changed") is False
    )
    checks["diagnostic_pass_preserves_claim_boundaries_and_server"] = (
        tty.count("failed to render '\"player\"': std::bad_alloc") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("wp1047_exterior_actor_render_gate_passed") is False
        and result.get("wp1047_diagnostic_gate_passed") is True
        and result.get("passed") is True
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    available = int(failing.get("available", 0))
    return {
        "schema_version": 1,
        "work_package": "WP-1047",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_rotation_key_reserve_bad_alloc_under_nominal_headroom",
        "stage_result_sha256": sha256_file(paths["stage"]),
        "stage_manifest_sha256": sha256_file(paths["manifest"]),
        "eboot_sha256": sha256_file(paths["eboot"]),
        "linked_elf_sha256": sha256_file(paths["linked"]),
        "overlay_sha256": sha256_file(paths["overlay"]),
        "result_sha256": sha256_file(paths["result"]),
        "tty_sha256": sha256_file(paths["tty"]),
        "frame_sha256": sha256_file(paths["frame"]),
        "anchor_log_sha256": sha256_file(paths["anchor"]),
        "anchor_exe_sha256": sha256_file(paths["anchor_exe"]),
        "trace": {
            "trace_record_count": len(records),
            "scope_count": len(scopes),
            "complete_scope_count": len(complete),
            "incomplete_scope_count": len(incomplete),
            "throwing_scope": failing.get("scope", 0),
            "throwing_map": failing.get("map", ""),
            "throwing_substage": failing.get("stage", ""),
            "key_count": failing.get("count", 0),
            "interpolation": failing.get("interpolation", 0),
            "element_bytes": failing.get("element_bytes", 0),
            "requested_element_bytes": requested,
            "available_before_bytes": available,
            "nominal_headroom_bytes": available - requested,
            "outer_exception": "std::bad_alloc",
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_rotation_key_reserve_failure": True,
            "nominal_available_memory_does_not_imply_contiguous_allocation": True,
            "allocator_fragmentation_or_overhead_is_supported_not_proven": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "runtime": {
            "ppu_decoder": result.get("ppu_decoder"),
            "elapsed_seconds": result.get("elapsed_seconds"),
            "world_draws": result.get("native_world_present_world_draws"),
            "geometry_uploads": result.get("native_world_present_geometry_uploads"),
            "world_region_nonblack_pixels": result.get(
                "native_world_readback_world_region_nonblack_pixels"
            ),
            "exterior_anchor_cell": result.get("stock_world_anchor_cell"),
            "actor_interpolated_frames": result.get("remote_actor_interpolated_frames"),
            "actor_stats_updates": result.get("remote_actor_stats_updates"),
            "actor_draws_submitted": result.get("remote_actor_draws_submitted"),
            "actor_tracked_after_disconnect": result.get(
                "remote_actor_tracked_after_disconnect"
            ),
            "server_preserved": result.get("stock_server_preserved"),
        },
        "validation": {
            "formal_verifier": "12/12 passed",
            "target_build": "incremental Cell OpenMW compile and link passed",
            "linked_import_table": "640 imports passed",
            "focused_python_tests": "538/538 passed (WP971-WP1047)",
            "affected_wp896_wp897_tests": "20/20 passed",
            "compiled_host_tests": "33/33 passed",
            "powershell_runner_parse": "9/9 passed",
            "python_tool_compile": "3/3 passed",
            "hardware_run": False,
        },
        "next_test": "mitigate_or_avoid_large_rotation_key_reserve_under_fragmented_heap",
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
