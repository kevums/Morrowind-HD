#!/usr/bin/env python3
"""Stage clean WP1049 compact-key images for one explicit session mode."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_cloud_finish_disabled_a8_rpcs3_wp1028 as stage_wp1028
import stage_owned_goty_tes3mp_current_shared_image_wp1035 as stage_wp1035


ROOT = Path(__file__).resolve().parents[1]
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1049-clean-compact-quaternion-keys-nativepack-v1"
)
SOURCE_STACK = ROOT / (
    "overlays/openmw-0.51.0/wp1049-clean-compact-key-source-stack.json"
)
DEFAULT_PROFILE = stage_wp1035.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1035.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = (
    "6b78e5c84385c3a808338cab5995792b4bc33f2477cf1615a1610fefb5a27d1e"
)
LINKED_ELF_SHA256 = (
    "b409189062ee9e1b305f72edf249f0d47d02ae0d166f0688e744f70867eb73fe"
)
SOURCE_STACK_SHA256 = (
    "77c5e6c69bf693913dba45f956dba1a67e36ec98fc86d0140a081e5c2395c6e4"
)
SOURCE_EBOOT_SHA256 = (
    "ac1f71abee60fb4bc07c0340e0a4dd7eeb8cf441fd63a2462c0057be45ea16f3"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SESSION_SELECTOR = Path("USRDIR/openmw/session-mode.txt")
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
DEEP_TRACE_SENTINELS = {
    f"wp{work_package}-{suffix}.enabled"
    for work_package, suffix in (
        (1038, "scene-add-object-trace"),
        (1039, "rendering-insertion-substage-trace"),
        (1040, "objects-insert-npc-substage-trace"),
        (1041, "npc-animation-construction-layer-trace"),
        (1042, "update-npc-base-substage-trace"),
        (1043, "base-anim-source-substage-trace"),
        (1044, "keyframe-get-substage-trace"),
        (1045, "nif-reader-parse-substage-trace"),
        (1046, "ni-keyframe-data-read-substage-trace"),
        (1047, "vector3-key-map-read-substage-trace"),
    )
}
SESSION_SOURCES = {
    "single-player": {
        "root": stage_wp1028.DEFAULT_OUTPUT_ROOT,
        "result": "8122a8c18961ed1e36070e6630f517048492a543195276e606cb52a87a4e36dc",
        "manifest": "87ef73981f6829197f88a407eebd2f5bf8d816440959489fef26d72ca02aef47",
        "work_package": "WP-1028",
        "files": 385,
        "selector": b"single-player\n",
        "single_player_sentinel": True,
        "default_output": ROOT
        / "artifacts/diagnostics/"
        "wp1049-owned-goty-single-player-clean-compact-keys-rpcs3-v1",
    },
    "tes3mp": {
        "root": stage_wp1035.DEFAULT_OUTPUT_ROOT,
        "result": "0682cc692c9e07e565cfa1873a8b4e8f601fc394aedd6ff46232433cd7227aca",
        "manifest": "276e62b6bd0820a152051631aa7a7e8c1811c8d45ff25fe3f72c9f049a0d7f61",
        "work_package": "WP-1035",
        "files": 384,
        "selector": b"tes3mp\n",
        "single_player_sentinel": False,
        "default_output": ROOT
        / "artifacts/diagnostics/"
        "wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-v1",
    },
}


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


def verify_source_stack() -> dict[str, object]:
    if sha256_file(SOURCE_STACK) != SOURCE_STACK_SHA256:
        raise ValueError("WP-1049 source-stack manifest drifted")
    stack = json.loads(SOURCE_STACK.read_text(encoding="utf-8"))
    paths = [stack["retained_overlay"], *stack["reversed_overlays_in_order"]]
    for entry in paths:
        path = (ROOT / entry["path"]).resolve(strict=True)
        if sha256_file(path) != entry["sha256"]:
            raise ValueError(f"WP-1049 source-stack overlay drifted: {path}")
    if len(stack["reversed_overlays_in_order"]) != 10:
        raise ValueError("WP-1049 deep-observer removal list drifted")
    return stack


def build_stage(
    session: str,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_info = SESSION_SOURCES[session]
    source_root = Path(source_info["root"])
    source_stage = (source_root / "stage").resolve(strict=True)
    source_result_path = (source_root / "result.json").resolve(strict=True)
    source_manifest = (source_root / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1049-linked.elf").resolve(
        strict=True
    )
    output_root = stage_wp770.validate_output_root(output_root)
    stack = verify_source_stack()

    if sha256_file(source_result_path) != source_info["result"]:
        raise ValueError(f"WP-1049 {session} source result drifted")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != source_info["work_package"]:
        raise ValueError(f"WP-1049 {session} source work package drifted")
    if sha256_file(source_manifest) != source_info["manifest"]:
        raise ValueError(f"WP-1049 {session} source manifest drifted")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError(f"WP-1049 {session} source EBOOT drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != source_info["selector"]:
        raise ValueError(f"WP-1049 {session} selector drifted")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists() is not source_info[
        "single_player_sentinel"
    ]:
        raise ValueError(f"WP-1049 {session} single-player sentinel drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1049 EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1049 linked ELF drifted")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != source_info["files"]:
        raise ValueError(f"WP-1049 {session} source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1049 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1049 source file drifted: {relative}")
    enabled = {
        path.name for path in (source_stage / "USRDIR/openmw").glob("*.enabled")
    }
    if enabled & DEEP_TRACE_SENTINELS:
        raise ValueError(f"WP-1049 {session} source retains a deep trace sentinel")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True),
        profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True),
    )
    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (building, output_root if force else None):
        if candidate is not None and candidate.exists():
            stage_wp805._remove_output_tree(candidate)
    if output_root.exists():
        raise FileExistsError(f"output already exists: {output_root}")
    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for _, relative in entries:
            source = eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != source_info["files"]:
            raise AssertionError(f"WP-1049 {session} stage file count drifted")
        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = manifest_dict(source_manifest)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        if output_entries != expected_entries:
            raise AssertionError(
                f"WP-1049 {session} differs from its source beyond EBOOT.BIN"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1049",
            "session": session,
            "purpose": (
                "run the compact quaternion-key repair without the accumulated "
                "WP1038-WP1047 deep diagnostic observers"
            ),
            "source_checkpoint": "e4284e2+WP1049",
            "source_work_package": source_info["work_package"],
            "source_result_sha256": source_info["result"],
            "source_manifest_sha256": source_info["manifest"],
            "source_eboot_sha256": SOURCE_EBOOT_SHA256,
            "source_files": source_info["files"],
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "linked_elf_import_count": 640,
            "source_stack_manifest_sha256": SOURCE_STACK_SHA256,
            "retained_overlay": stack["retained_overlay"],
            "removed_deep_observer_overlays": stack[
                "reversed_overlays_in_order"
            ],
            "removed_deep_observer_count": 10,
            "deep_trace_sentinels_present": False,
            "only_payload_change_from_source": "replace USRDIR/EBOOT.BIN",
            "compact_quaternion_keys_retained": True,
            "quaternion_key_element_bytes": 20,
            "explicit_session_selector": session,
            "single_player_sentinel_present": source_info[
                "single_player_sentinel"
            ],
            "enabled_sentinels": sorted(enabled),
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "initial_cell": "Unknown Shipwreck, Cabin",
            "tes3mp_host": "192.168.7.5" if session == "tes3mp" else None,
            "tes3mp_port": 25565 if session == "tes3mp" else None,
            "shared_engine_renderer_input_display_content_identical": True,
            "tes3mp_extra_session_network_layer": session == "tes3mp",
            "production_behavior_changed": True,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "physical_ps3_evidence": False,
        }
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        if building.exists():
            stage_wp805._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", choices=sorted(SESSION_SOURCES), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or SESSION_SOURCES[args.session][
        "default_output"
    ]
    result = build_stage(
        args.session,
        Path(output_root),
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
