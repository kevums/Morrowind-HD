#!/usr/bin/env python3
"""Verify the current-image TES3MP settled-exterior actor diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/wp1037-owned-goty-tes3mp-exterior-actor-settle-rpcs3-0001"
)
EARLY_EXTERIOR_DIR = ROOT / (
    "reports/runtime/wp1036-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-0003"
)
EXPECTED_EBOOT_SHA256 = (
    "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "276e62b6bd0820a152051631aa7a7e8c1811c8d45ff25fe3f72c9f049a0d7f61"
)
EXPECTED_ANCHOR_SHA256 = (
    "e0498aa8b68faf2d47a66d94719c153b263bb777729c3538346d4455237b3368"
)
EXPECTED_FRAME_SHA256 = (
    "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f"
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
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    early_result_path = EARLY_EXTERIOR_DIR / "result.json"
    early_anchor_path = EARLY_EXTERIOR_DIR / "stock-world-anchor.log"
    for path in (
        stage_result_path,
        stage_manifest_path,
        result_path,
        tty_path,
        frame_path,
        anchor_path,
        early_result_path,
        early_anchor_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = read_json(stage_result_path)
    result = read_json(result_path)
    early = read_json(early_result_path)
    tty = tty_path.read_text(encoding="utf-8-sig", errors="replace")
    anchor = anchor_path.read_text(encoding="utf-8-sig", errors="replace")
    early_anchor = early_anchor_path.read_text(
        encoding="utf-8-sig", errors="replace"
    )
    bad_alloc_count = tty.count("failed to render '\"player\"': std::bad_alloc")
    actor_scene = "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1" in tty
    actor_update = "OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE schema=1" in tty
    actor_disconnect = "OPENMW_PS3_TES3MP_REMOTE_ACTOR_DISCONNECT schema=1" in tty
    actor_render = "OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER schema=1" in tty
    actor_update_render = (
        "OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1" in tty
    )
    door_index = tty.index("OPENMW_PS3_WP961_DOOR_ACTION schema=1 stage=complete")
    actor_index = tty.index("OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1")

    checks: dict[str, bool] = {}
    checks["exact_current_target_and_stage_are_reused"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("exact_wp1035_tes3mp_stage_reused") is True
        and result.get("stage_payload_changed_for_wp1037") is False
    )
    checks["verified_static_decoder_and_visible_world_pass"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("wp895_gate_passed") is True
        and result.get("native_world_readback_passed") is True
        and sha256_file(frame_path) == EXPECTED_FRAME_SHA256
    )
    checks["settled_exterior_peer_handshake_passes"] = (
        result.get("exterior_settle_anchor_sha256") == EXPECTED_ANCHOR_SHA256
        and result.get("exterior_settle_anchor_host") == "192.168.7.5"
        and result.get("exterior_settle_delay_ms") == 165000
        and result.get("stock_world_anchor_cell") == "16,4"
        and "startup_delay_ms=165000" in anchor
        and "connected=1 preinit=1 request=1 response=1 status=ready" in anchor
        and "OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=1" in anchor
    )
    checks["actor_network_and_engine_lifecycle_passes"] = (
        actor_scene
        and actor_update
        and actor_disconnect
        and result.get("remote_actor_scene_marker_passed") is True
        and result.get("remote_actor_update_marker_passed") is True
        and result.get("remote_actor_disconnect_marker_passed") is True
        and result.get("remote_actor_deletes") == 1
        and result.get("remote_actor_tracked_after_disconnect") == 0
        and door_index < actor_index
    )
    checks["actor_native_submission_remains_absent"] = (
        not actor_render
        and not actor_update_render
        and result.get("remote_actor_render_marker_passed") is False
        and result.get("remote_actor_updated_render_marker_passed") is False
        and result.get("remote_actor_draws_submitted") == 0
        and result.get("remote_actor_updated_draws_submitted") == 0
        and result.get("exterior_actor_render_gate_passed") is False
    )
    checks["exact_actor_bad_alloc_repeats_after_settle"] = (
        bad_alloc_count == 1
        and result.get("exterior_actor_render_bad_alloc_count") == 1
        and result.get("exterior_actor_render_memory_failure_observed") is True
        and "OPENMW_PS3_REGION_SOUND_MEMORY_POLICY schema=1 result=suppress "
        "available=6135808 reserve=25165824" in tty
        and re.search(
            r"OPENMW_PS3_EXTERIOR_CACHE_TRIM schema=1 .* released=0", tty
        )
        is not None
    )
    checks["failure_persists_beyond_early_exterior_control"] = (
        "startup_delay_ms=150000" in early_anchor
        and early.get("stock_world_anchor_cell") == "16,4"
        and early.get("remote_actor_render_marker_passed") is False
        and early.get("remote_actor_update_marker_passed") is True
        and result.get("stock_world_anchor_startup_delay_ms") == 165000
        and result.get("exterior_settle_question_answered") is True
    )
    checks["diagnostic_pass_does_not_close_exterior_render_gate"] = (
        result.get("wp1037_diagnostic_gate_passed") is True
        and result.get("wp1037_exterior_actor_render_gate_passed") is False
        and result.get("passed") is True
    )
    checks["preserved_server_survives"] = (
        result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
    )
    checks["physical_and_sustained_claims_remain_open"] = (
        result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1037",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "settled_exterior_remote_actor_render_sustained_memory_failure",
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "stage_result_sha256": sha256_file(stage_result_path),
        "stage_manifest_sha256": sha256_file(stage_manifest_path),
        "decoder": result["ppu_decoder"],
        "cabin_frame_sha256": sha256_file(frame_path),
        "anchor": {
            "host": "192.168.7.5",
            "delay_ms": 165000,
            "cell": "16,4",
            "sha256": EXPECTED_ANCHOR_SHA256,
        },
        "memory": {
            "region_sound_checkpoint_available_bytes": 6135808,
            "exterior_cache_trim_released_bytes": 0,
            "actor_bad_alloc_count": bad_alloc_count,
        },
        "actor": {
            "created": actor_scene,
            "updated": actor_update,
            "removed": actor_disconnect,
            "initial_native_submission": actor_render,
            "updated_native_submission": actor_update_render,
        },
        "server": {
            "pid": result["stock_server_pid_before"],
            "preserved": result["stock_server_preserved"],
        },
        "claims": {
            "tes3mp_current_image_exterior_actor_memory_failure_sustained": True,
            "tes3mp_current_image_exterior_remote_actor_render": False,
            "tes3mp_sustained_session": False,
            "single_player_physical_start_to_visible_world": False,
            "tes3mp_physical_start_to_visible_world": False,
        },
        "next_test": "trace_scene_add_object_stage_and_memory_for_exterior_actor",
        "target_payload_changed": False,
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
