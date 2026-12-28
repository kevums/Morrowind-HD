#!/usr/bin/env python3
"""Verify the exact-current-image TES3MP remote-actor lifecycle RPCS3 gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as image_common


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/wp1036-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-0004"
)
ACCEPTED_BASE_DIR = ROOT / (
    "reports/runtime/wp1036-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-0002"
)
LATE_PEER_DIR = ROOT / (
    "reports/runtime/wp1036-owned-goty-tes3mp-current-remote-lifecycle-rpcs3-0003"
)
EXPECTED_EBOOT_SHA256 = (
    "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
)
EXPECTED_STAGE_MANIFEST_SHA256 = (
    "276e62b6bd0820a152051631aa7a7e8c1811c8d45ff25fe3f72c9f049a0d7f61"
)
EXPECTED_STAGE_RESULT_SHA256 = (
    "0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca"
)
EXPECTED_CONFIG_SHA256 = (
    "3f7abf5bbd7174ab8817dcb06c90f62efce3937f264143997cde2487cc272616"
)
EXPECTED_ANCHOR_SHA256 = (
    "410530a1078b0947194c848e8d0343a8a6878a0388b1874d583897cfde43766f"
)
EXPECTED_CABIN_FRAME_SHA256 = (
    "e47620a8c9d6adeed288178f9d38713a07be64540d46d7024b5166a430e7df3f"
)

SCENE_RE = re.compile(
    r"OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1 "
    r"guid=(\d+) actor_creates=(\d+) references=(\d+) node=1"
)
RENDER_RE = re.compile(
    r"OPENMW_PS3_TES3MP_REMOTE_ACTOR_RENDER schema=1 "
    r"visited=(\d+) submitted=(\d+) geometry_uploads=(\d+) passed=1"
)
UPDATE_RE = re.compile(
    r"OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE schema=1 guid=(\d+) "
    r"target_y=(-?[0-9.]+) applied_y=(-?[0-9.]+) "
    r"health_expected=(-?[0-9.]+) health_applied=(-?[0-9.]+) "
    r"interpolated_frames=(\d+) stats_updates=(\d+) passed=1"
)
UPDATE_RENDER_RE = re.compile(
    r"OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE_RENDER schema=1 "
    r"visited=(\d+) submitted=(\d+) geometry_uploads=(\d+) passed=1"
)
DISCONNECT_RE = re.compile(
    r"OPENMW_PS3_TES3MP_REMOTE_ACTOR_DISCONNECT schema=1 guid=(\d+) "
    r"disconnects=(\d+) actor_deletes=(\d+) references=(\d+) "
    r"tracked=(\d+) passed=1"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def manifest_dict(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    stage_result_path = stage_root / "result.json"
    stage_manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    config_path = evidence_dir / "effective-config.yml"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    anchor_path = evidence_dir / "stock-world-anchor.log"
    marker_names = {
        "scene": "guest-remote-actor-scene.txt",
        "render": "guest-remote-actor-render.txt",
        "update": "guest-remote-actor-update.txt",
        "update_render": "guest-remote-actor-update-render.txt",
        "disconnect": "guest-remote-actor-disconnect.txt",
    }
    required = [
        stage_result_path,
        stage_manifest_path,
        result_path,
        tty_path,
        config_path,
        frame_path,
        anchor_path,
        *(evidence_dir / name for name in marker_names.values()),
        ACCEPTED_BASE_DIR / "result.json",
        ACCEPTED_BASE_DIR / "guest-native-world-frame.ppm",
        LATE_PEER_DIR / "result.json",
        LATE_PEER_DIR / "TTY.log",
    ]
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)

    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    result = json.loads(read_text(result_path))
    accepted_base = json.loads(read_text(ACCEPTED_BASE_DIR / "result.json"))
    late_result = json.loads(read_text(LATE_PEER_DIR / "result.json"))
    tty = read_text(tty_path)
    late_tty = read_text(LATE_PEER_DIR / "TTY.log")
    anchor = read_text(anchor_path)
    markers = {
        key: read_text(evidence_dir / name) for key, name in marker_names.items()
    }
    manifest = manifest_dict(stage_manifest_path)
    width, height, _ = image_common.read_ppm(frame_path)

    scene = SCENE_RE.search(markers["scene"])
    render = RENDER_RE.search(markers["render"])
    update = UPDATE_RE.search(markers["update"])
    update_render = UPDATE_RENDER_RE.search(markers["update_render"])
    disconnect = DISCONNECT_RE.search(markers["disconnect"])
    actor_guid = scene.group(1) if scene else ""

    checks: dict[str, bool] = {}
    checks["exact_current_shared_stage_is_reused"] = (
        sha256_file(stage_result_path) == EXPECTED_STAGE_RESULT_SHA256
        and sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and stage.get("work_package") == "WP-1035"
        and stage.get("source_work_package") == "WP-1028"
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
    )
    checks["no_wp1036_target_payload_change_or_ab_sentinel"] = (
        result.get("exact_wp1035_tes3mp_stage_reused") is True
        and result.get("stage_payload_changed_for_wp1036") is False
        and result.get("remote_actor_extra_sentinel_required") is False
        and "USRDIR/openmw/wp898-remote-actor-ab.enabled" not in manifest
    )
    checks["static_decoder_is_requested_observed_and_captured"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("ppu_decoder_observation_count") == 1
        and sha256_file(config_path) == EXPECTED_CONFIG_SHA256
    )
    checks["current_session_reaches_visible_cabin"] = (
        result.get("session_mode") == 1
        and result.get("session_ready") is True
        and result.get("explicit_automation_target_observed") is True
        and result.get("owned_goty_all_masters_loaded") is True
        and result.get("cell_activation_observed") is True
        and "Loading cell Unknown Shipwreck, Cabin" in tty
        and result.get("native_world_presented") is True
        and result.get("native_world_readback_world_region_nonblack_pixels", 0) > 0
        and [width, height] == [1280, 720]
    )
    current_frame_sha256 = sha256_file(frame_path)
    accepted_frame_sha256 = sha256_file(
        ACCEPTED_BASE_DIR / "guest-native-world-frame.ppm"
    )
    checks["accepted_cabin_rgb_frame_is_exactly_repeated"] = (
        current_frame_sha256 == EXPECTED_CABIN_FRAME_SHA256
        and accepted_frame_sha256 == EXPECTED_CABIN_FRAME_SHA256
        and accepted_base.get("native_world_readback_passed") is True
        and accepted_base.get("native_world_readback_depth_different_pixels", 0) > 0
        and result.get("native_world_readback_independent_passed") is True
        and result.get("auxiliary_depth_snapshot_required_for_remote_lifecycle")
        is False
    )
    checks["early_lan_peer_handshake_and_cabin_anchor_pass"] = (
        result.get("stock_lifecycle_anchor_sha256") == EXPECTED_ANCHOR_SHA256
        and result.get("stock_lifecycle_anchor_host") == "192.168.7.5"
        and result.get("stock_world_anchor_startup_delay_ms") == 120000
        and "host=192.168.7.5 port=25565 connected=1 preinit=1 request=1 response=1"
        in anchor
        and "cell=Unknown Shipwreck, Cabin" in anchor
        and "OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=1" in anchor
    )
    checks["remote_actor_is_created_and_submitted"] = bool(
        scene
        and render
        and int(scene.group(2)) == 1
        and int(scene.group(3)) == 1
        and int(render.group(1)) == 21
        and int(render.group(2)) == 21
        and int(render.group(3)) == 32
        and markers["scene"].strip() in tty
        and markers["render"].strip() in tty
    )
    checks["remote_actor_transform_health_and_updated_submission_pass"] = bool(
        update
        and update_render
        and update.group(1) == actor_guid
        and abs(float(update.group(2)) - float(update.group(3))) <= 0.001
        and abs(float(update.group(4)) - 73.25) <= 0.001
        and abs(float(update.group(5)) - 73.25) <= 0.001
        and int(update.group(6)) > 0
        and int(update.group(7)) > 0
        and int(update_render.group(1)) == 21
        and int(update_render.group(2)) == 21
        and int(update_render.group(3)) == 200
        and markers["update"].strip() in tty
        and markers["update_render"].strip() in tty
    )
    checks["remote_actor_disconnect_removes_engine_reference"] = bool(
        disconnect
        and disconnect.group(1) == actor_guid
        and int(disconnect.group(2)) == 1
        and int(disconnect.group(3)) == 1
        and int(disconnect.group(4)) == 0
        and int(disconnect.group(5)) == 0
        and markers["disconnect"].strip() in tty
    )
    checks["late_exterior_peer_failure_is_isolated_to_actor_render_memory"] = (
        late_result.get("remote_actor_scene_marker_passed") is True
        and late_result.get("remote_actor_update_marker_passed") is True
        and late_result.get("remote_actor_disconnect_marker_passed") is True
        and late_result.get("remote_actor_render_marker_passed") is False
        and "failed to render '\"player\"': std::bad_alloc" in late_tty
        and late_result.get("stock_world_anchor_cell") == "16,4"
    )
    checks["preserved_server_survives_lifecycle"] = (
        result.get("stock_server_pid_before") == 5456
        and result.get("stock_server_preserved") is True
    )
    checks["composed_wp1036_gate_passes"] = (
        result.get("current_shared_runtime_gate_passed") is True
        and result.get("wp897_lifecycle_subgates_passed") is True
        and result.get("current_remote_actor_created_and_rendered") is True
        and result.get("current_remote_actor_updated_and_rendered") is True
        and result.get("current_remote_actor_removed") is True
        and result.get("wp1036_gate_passed") is True
        and result.get("passed") is True
    )
    checks["physical_and_sustained_claims_remain_open"] = (
        result.get("rpcs3_is_physical_ps3_evidence") is False
        and result.get("shared_engine_renderer_input_display_content_identical")
        is True
        and result.get("tes3mp_extra_session_network_remote_actor_layer") is True
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1036",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "exact_current_tes3mp_remote_actor_cabin_lifecycle_rpcs3_pass",
        "stage_result_sha256": sha256_file(stage_result_path),
        "stage_manifest_sha256": sha256_file(stage_manifest_path),
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "decoder": result["ppu_decoder"],
        "anchor": {
            "sha256": EXPECTED_ANCHOR_SHA256,
            "host": "192.168.7.5",
            "startup_delay_ms": 120000,
            "cell": result["stock_world_anchor_cell"],
        },
        "actor": {
            "guid": actor_guid,
            "initial_draws_submitted": int(render.group(2)) if render else 0,
            "updated_draws_submitted": int(update_render.group(2))
            if update_render
            else 0,
            "updated_geometry_uploads": int(update_render.group(3))
            if update_render
            else 0,
            "interpolated_frames": int(update.group(6)) if update else 0,
            "stats_updates": int(update.group(7)) if update else 0,
            "health": float(update.group(5)) if update else 0.0,
            "removed": bool(disconnect),
        },
        "cabin_readback": {
            "dimensions": [width, height],
            "frame_sha256": current_frame_sha256,
            "accepted_repeat": current_frame_sha256 == accepted_frame_sha256,
            "world_region_nonblack_pixels": result[
                "native_world_readback_world_region_nonblack_pixels"
            ],
            "auxiliary_depth_different_pixels": result[
                "native_world_readback_depth_different_pixels"
            ],
        },
        "late_exterior_control": {
            "evidence": str(LATE_PEER_DIR),
            "cell": late_result["stock_world_anchor_cell"],
            "actor_created_updated_removed": True,
            "actor_submitted": False,
            "render_failure": "std::bad_alloc",
        },
        "server": {
            "pid": result["stock_server_pid_before"],
            "preserved": result["stock_server_preserved"],
        },
        "claims": {
            "tes3mp_current_image_remote_actor_cabin_lifecycle": True,
            "tes3mp_exterior_remote_actor_rendering": False,
            "tes3mp_sustained_session": False,
            "tes3mp_physical_start_to_visible_world": False,
            "single_player_physical_start_to_visible_world": False,
        },
        "next_test": "current_image_tes3mp_exterior_remote_actor_render_memory",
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
