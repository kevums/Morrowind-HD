#!/usr/bin/env python3
"""Verify the WP1038 settled-exterior scene-add-object stage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1038-owned-goty-tes3mp-scene-add-object-stage-trace-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/"
    "wp1038-owned-goty-tes3mp-scene-add-object-stage-trace-rpcs3-0001"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1038-scene-add-object-stage-trace-nativepack-v1"
)
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1038-ps3-scene-add-object-stage-trace.patch"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "278ce390c5a66659118254abf251e50e5d04f9875106ceec6242defd41f021ac"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "b39b095c1224c7a413ea2a1bb3b15ad33ae004d11cabc27e98abceb338d41957"
)
EXPECTED_SOURCE_RESULT_SHA256 = (
    "0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca"
)
EXPECTED_EBOOT_SHA256 = (
    "414827cf9545fb28a8288fe581ad98b4139429c88b119019b0ca332ba198fff0"
)
EXPECTED_LINKED_ELF_SHA256 = (
    "cfd863739789d69060c97d5ded3246904f4942d11b14e09dbd5a95b28e72f567"
)
EXPECTED_OVERLAY_SHA256 = (
    "db3cc55abb0482f51bec42b0a220f54790c47fcf75d9911b39f1234ab4814b01"
)
EXPECTED_RESULT_SHA256 = (
    "14b1996ea256feb0b0694d0b88fdd9e25f734f00a22b1803ea8de0c09c25167f"
)
EXPECTED_TTY_SHA256 = (
    "cfa3dac031e3c8a0f7dc651b1d39bc75fd3027858d74764ad2ae20a14bf2cebb"
)
EXPECTED_FRAME_SHA256 = (
    "37044db84972825ee61eac8a44b6da587191725c5a21192d9c4df3ec87ce8178"
)
EXPECTED_ANCHOR_SHA256 = (
    "e0498aa8b68faf2d47a66d94719c153b263bb777729c3538346d4455237b3368"
)
TRACE_PATTERN = re.compile(
    r"OPENMW_PS3_WP1038_SCENE_ADD_OBJECT_STAGE schema=1 ref=player "
    r"event=(?P<event>[a-z_]+) stage=(?P<stage>[a-z_]+) "
    r"memory_result=(?P<memory_result>-?\d+) total=(?P<total>\d+) "
    r"available=(?P<available>\d+) exception=(?P<exception>\S+)"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_root / "result.json"
    stage_manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    eboot_path = stage_root / "stage/USRDIR/EBOOT.BIN"
    sentinel_path = (
        stage_root
        / "stage/USRDIR/openmw/wp1038-scene-add-object-trace.enabled"
    )
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    linked_elf_path = NATIVEPACK_ROOT / "openmw-wp1038-linked.elf"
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
    records = [
        {
            "event": match.group("event"),
            "stage": match.group("stage"),
            "memory_result": int(match.group("memory_result")),
            "total": int(match.group("total")),
            "available": int(match.group("available")),
            "exception": match.group("exception"),
        }
        for match in TRACE_PATTERN.finditer(tty)
    ]
    sequence = [f"{record['event']}:{record['stage']}" for record in records]
    before = records[0] if records else {}
    exception = records[1] if len(records) > 1 else {}
    generic_failure = "failed to render '\"player\"': std::bad_alloc"

    checks: dict[str, bool] = {}
    checks["exact_trace_image_and_stage_are_hash_pinned"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and sha256_file(eboot_path) == EXPECTED_EBOOT_SHA256
        and sha256_file(linked_elf_path) == EXPECTED_LINKED_ELF_SHA256
        and sha256_file(OVERLAY) == EXPECTED_OVERLAY_SHA256
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
        and stage.get("diagnostic_trace_only") is True
        and stage.get("production_behavior_changed") is False
    )
    checks["stage_diff_is_only_eboot_and_trace_sentinel"] = (
        stage.get("stage_files") == 385
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1035")
        == [
            "replace USRDIR/EBOOT.BIN with the trace-only WP1038 image",
            "add USRDIR/openmw/wp1038-scene-add-object-trace.enabled",
        ]
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_present_world_draws") == 15
        and result.get("native_world_present_geometry_uploads") == 342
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
        and result.get("remote_actor_interpolated_frames") == 78
        and result.get("remote_actor_stats_updates") == 2
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
    )
    checks["ordered_trace_identifies_rendering_insertion"] = (
        len(records) == 2
        and sequence == ["before:rendering", "exception:rendering"]
        and before.get("memory_result") == 0
        and exception.get("memory_result") == 0
        and exception.get("exception") == "std::bad_alloc"
        and result.get("scene_add_object_throwing_stage") == "rendering"
        and result.get("scene_add_object_stage_identified") is True
    )
    checks["physics_navigation_and_scale_are_not_entered"] = (
        not any(
            record["stage"] in {"physics_navigation", "scale"}
            for record in records
        )
        and "after:rendering"
        not in result.get("scene_add_object_selected_sequence", [])
    )
    checks["memory_boundary_is_exact_and_monotonic"] = (
        before.get("total") == 223346688
        and exception.get("total") == 223346688
        and before.get("available") == 4300800
        and exception.get("available") == 3514368
        and int(before.get("available", 0))
        - int(exception.get("available", 0))
        == 786432
        and result.get("scene_add_object_available_before_bytes") == 4300800
        and result.get("scene_add_object_available_at_exception_bytes")
        == 3514368
    )
    checks["generic_failure_and_zero_native_submission_align"] = (
        tty.count(generic_failure) == 1
        and result.get("scene_add_object_generic_bad_alloc_count") == 1
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("exterior_actor_render_gate_passed") is False
        and result.get("wp1038_exterior_actor_render_gate_passed") is False
    )
    checks["diagnostic_gate_passes_without_closing_product_gate"] = (
        result.get("passed") is True
        and result.get("wp1038_diagnostic_gate_passed") is True
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )
    checks["accepted_files_and_preserved_server_are_exact"] = (
        sha256_file(result_path) == EXPECTED_RESULT_SHA256
        and sha256_file(tty_path) == EXPECTED_TTY_SHA256
        and result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1038",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exterior_remote_actor_rendering_insertion_bad_alloc",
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
            "sequence": sequence,
            "throwing_stage": "rendering",
            "exception": "std::bad_alloc",
            "available_before_bytes": 4300800,
            "available_at_exception_bytes": 3514368,
            "available_delta_bytes": -786432,
            "physics_navigation_entered": False,
            "scale_entered": False,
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
            "tes3mp_current_image_exterior_actor_throwing_stage_identified": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_remote_player_rendering_insertion_substage",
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
