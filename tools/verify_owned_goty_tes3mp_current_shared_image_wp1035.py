#!/usr/bin/env python3
"""Verify the current shared-image TES3MP start-to-visible-cabin RPCS3 gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import verify_owned_goty_cloud_frozen_pixel_ab_rpcs3_wp1006 as image_common


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1028-owned-goty-cloud-finish-disabled-a8-rpcs3-v1"
)
DEFAULT_STAGE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-v1"
)
DEFAULT_EVIDENCE_DIR = ROOT / (
    "reports/runtime/wp1035-owned-goty-tes3mp-current-shared-image-rpcs3-0001"
)
EXPECTED_EBOOT_SHA256 = "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
EXPECTED_SOURCE_RESULT_SHA256 = "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc"
EXPECTED_SOURCE_MANIFEST_SHA256 = "87ef73981f6829197f88a407eebd2f5bf8d816440959489fef26d72ca02aef47"
EXPECTED_STAGE_MANIFEST_SHA256 = "276e62b6bd0820a152051631aa7a7e8c1811c8d45ff25fe3f72c9f049a0d7f61"
EXPECTED_CONFIG_SHA256 = "3f7abf5bbd7174ab8817dcb06c90f62efce3937f264143997cde2487cc272616"
SESSION_SELECTOR = "USRDIR/openmw/session-mode.txt"
SINGLE_PLAYER_SENTINEL = "USRDIR/openmw/wp894-single-player.enabled"
PRESENT_RE = re.compile(
    r"OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=(\d+) "
    r"status=([a-z_]+) frames=(\d+) presents=(\d+) buffer=(\d+) "
    r"world_draws=(\d+) draws=(\d+) geometry_uploads=(\d+)"
)
PACKET_RE = re.compile(r"OPENMW_PS3_TES3MP_GAME_SHELL_PACKET id=(\d+)")
DECODER_RE = re.compile(r"^\s*PPU Decoder:\s*(.+?)\s*$", re.MULTILINE)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest_dict(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def verify(stage_root: Path, evidence_dir: Path) -> dict[str, object]:
    stage_root = stage_root.resolve(strict=True)
    evidence_dir = evidence_dir.resolve(strict=True)
    source_result_path = SOURCE_ROOT / "result.json"
    source_manifest_path = SOURCE_ROOT / "PAYLOAD-SHA256SUMS"
    stage_result_path = stage_root / "result.json"
    stage_manifest_path = stage_root / "PAYLOAD-SHA256SUMS"
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    rpcs3_log_path = evidence_dir / "RPCS3.log"
    effective_config_path = evidence_dir / "effective-config.yml"
    present_path = evidence_dir / "guest-native-world-present-trace.txt"
    frame_path = evidence_dir / "guest-native-world-frame.ppm"
    for path in (
        source_result_path,
        source_manifest_path,
        stage_result_path,
        stage_manifest_path,
        result_path,
        tty_path,
        rpcs3_log_path,
        effective_config_path,
        present_path,
        frame_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    stage = json.loads(stage_result_path.read_text(encoding="utf-8"))
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    rpcs3_log = rpcs3_log_path.read_text(encoding="utf-8-sig", errors="replace")
    effective_config = effective_config_path.read_text(encoding="utf-8-sig")
    source_manifest = manifest_dict(source_manifest_path)
    stage_manifest = manifest_dict(stage_manifest_path)
    removed = sorted(set(source_manifest) - set(stage_manifest))
    added = sorted(set(stage_manifest) - set(source_manifest))
    changed = sorted(
        path
        for path in set(source_manifest) & set(stage_manifest)
        if source_manifest[path] != stage_manifest[path]
    )
    presentation = [
        {
            "stage": int(match.group(1)),
            "status": match.group(2),
            "frames": int(match.group(3)),
            "presents": int(match.group(4)),
            "buffer": int(match.group(5)),
            "world_draws": int(match.group(6)),
            "draws": int(match.group(7)),
            "geometry_uploads": int(match.group(8)),
        }
        for match in PRESENT_RE.finditer(present_path.read_text(encoding="utf-8"))
    ]
    packet_ids = [int(value) for value in PACKET_RE.findall(tty)]
    decoder_log = DECODER_RE.findall(rpcs3_log)
    decoder_config = DECODER_RE.findall(effective_config)
    width, height, _ = image_common.read_ppm(frame_path)

    checks: dict[str, bool] = {}
    checks["exact_current_shared_image_retained"] = (
        sha256_file(source_result_path) == EXPECTED_SOURCE_RESULT_SHA256
        and source_result.get("work_package") == "WP-1028"
        and sha256_file(source_manifest_path) == EXPECTED_SOURCE_MANIFEST_SHA256
        and source_result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and stage.get("source_result_sha256") == EXPECTED_SOURCE_RESULT_SHA256
        and stage.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
        and result.get("eboot_sha256") == EXPECTED_EBOOT_SHA256
    )
    checks["stage_diff_is_tes3mp_selector_only"] = (
        sha256_file(stage_manifest_path) == EXPECTED_STAGE_MANIFEST_SHA256
        and removed == [SINGLE_PLAYER_SENTINEL]
        and not added
        and changed == [SESSION_SELECTOR]
        and stage.get("explicit_session_selector") == "tes3mp"
        and stage.get("single_player_sentinel_present") is False
        and stage.get("only_payload_changes_from_wp1028")
        == [
            "replace USRDIR/openmw/session-mode.txt with tes3mp",
            "remove USRDIR/openmw/wp894-single-player.enabled",
        ]
    )
    checks["shared_boundary_is_explicit"] = (
        stage.get("shared_engine_renderer_input_display_content_identical") is True
        and stage.get("tes3mp_extra_session_network_layer") is True
        and result.get("shared_engine_renderer_input_display_content_identical")
        is True
        and result.get("tes3mp_extra_session_network_layer") is True
    )
    checks["static_decoder_is_requested_observed_and_captured"] = (
        result.get("ppu_decoder_requested") == "Interpreter (static)"
        and result.get("ppu_decoder") == "Interpreter (static)"
        and result.get("ppu_decoder_request_honored") is True
        and result.get("ppu_decoder_observation_count") == 1
        and decoder_log == ["Interpreter (static)"]
        and decoder_config == ["Interpreter (static)"]
        and sha256_file(effective_config_path) == EXPECTED_CONFIG_SHA256
    )
    checks["tes3mp_session_and_packet_sequence_pass"] = (
        result.get("session_mode") == 1
        and result.get("expected_session_mode") == "Tes3mp"
        and result.get("session_ready") is True
        and result.get("explicit_tes3mp_selector_observed") is True
        and result.get("tes3mp_handoff_observed") is True
        and result.get("tes3mp_shell_observed") is True
        and result.get("tes3mp_config_observed") is True
        and packet_ids == [16, 220, 139]
        and result.get("tes3mp_result_observed") is True
        and result.get("single_player_result_absent") is True
        and result.get("tes3mp_session_gate_passed") is True
    )
    checks["preserved_server_survives_gate"] = (
        result.get("tes3mp_server_pid") == 5456
        and result.get("tes3mp_server_preserved") is True
    )
    checks["owned_goty_shipwreck_cabin_activates"] = (
        result.get("owned_goty_all_masters_loaded") is True
        and result.get("initial_shipwreck_cabin_observed") is True
        and tty.count("Loading cell Unknown Shipwreck, Cabin") == 1
        and result.get("cell_activation_observed") is True
    )
    checks["native_world_presentation_sequence_passes"] = (
        [record["stage"] for record in presentation] == [1, 2, 3, 4]
        and [record["status"] for record in presentation]
        == ["requested", "world_frame_ended", "filter_ready", "presented"]
        and presentation[-1]["world_draws"] == 15
        and presentation[-1]["geometry_uploads"] == 343
        and result.get("native_world_presented") is True
    )
    checks["native_world_readback_is_valid_and_nonblack"] = (
        [width, height] == [1280, 720]
        and result.get("native_world_readback_passed") is True
        and result.get("native_world_readback_independent_passed") is True
        and result.get("native_world_readback_world_region_nonblack_pixels") == 2175
        and result.get("owned_goty_visible_world_gate_passed") is True
    )
    checks["gate_passes_without_fatal"] = (
        result.get("fatal_lines") == 0
        and result.get("cell_enomem_lines") == 0
        and result.get("wp1035_gate_passed") is True
        and result.get("passed") is True
    )
    checks["physical_and_later_multiplayer_claims_remain_open"] = (
        stage.get("rpcs3_only") is True
        and stage.get("physical_ps3_evidence") is False
        and stage.get("physical_hardware_target") is False
        and result.get("rpcs3_is_physical_ps3_evidence") is False
    )

    passed = all(checks.values())
    return {
        "schema_version": 1,
        "work_package": "WP-1035",
        "passed": passed,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "classification": "current_shared_image_tes3mp_start_to_visible_shipwreck_cabin_rpcs3_pass",
        "stage_result": str(stage_result_path),
        "stage_result_sha256": sha256_file(stage_result_path),
        "source_result_sha256": sha256_file(source_result_path),
        "source_manifest_sha256": sha256_file(source_manifest_path),
        "stage_manifest_sha256": sha256_file(stage_manifest_path),
        "manifest_delta": {
            "removed": removed,
            "added": added,
            "changed": changed,
        },
        "eboot_sha256": EXPECTED_EBOOT_SHA256,
        "decoder": result["ppu_decoder"],
        "packet_ids": packet_ids,
        "server": {
            "pid": result["tes3mp_server_pid"],
            "start_time_utc": result["tes3mp_server_start_time_utc"],
            "preserved": result["tes3mp_server_preserved"],
        },
        "initial_cell": "Unknown Shipwreck, Cabin",
        "presentation": presentation,
        "readback": {
            "dimensions": [width, height],
            "frame_sha256": sha256_file(frame_path),
            "world_region_nonblack_pixels": result[
                "native_world_readback_world_region_nonblack_pixels"
            ],
            "image_hash": result["native_world_readback_image_hash"],
        },
        "elapsed_seconds": result["elapsed_seconds"],
        "claims": {
            "tes3mp_emulator_start_to_visible_shipwreck_cabin": True,
            "tes3mp_remote_actor_current_image": False,
            "tes3mp_sustained_session": False,
            "tes3mp_physical_start_to_visible_world": False,
            "single_player_physical_start_to_visible_world": False,
        },
        "next_test": "current_shared_image_tes3mp_remote_actor_create_update_render_remove_gate",
        "production_behavior_changed": False,
        "physical_ps3_evidence": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-root", type=Path, default=DEFAULT_STAGE_ROOT)
    parser.add_argument(
        "--evidence-dir", type=Path, default=DEFAULT_EVIDENCE_DIR
    )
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
