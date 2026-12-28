#!/usr/bin/env python3
"""Stage the WP1041 TES3MP NpcAnimation construction-layer trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_tes3mp_objects_insert_npc_substage_trace_wp1040 as stage_wp1040


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = stage_wp1040.DEFAULT_OUTPUT_ROOT
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1041-npc-animation-construction-layer-trace-nativepack-v2"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1041-owned-goty-tes3mp-npc-animation-construction-layer-trace-rpcs3-v2"
)
DEFAULT_PROFILE = stage_wp1040.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1040.DEFAULT_REFERENCE_AUDIT
SOURCE_RESULT_SHA256 = (
    "6c65d1b86462fae5aa9b57300e6e9c6c2ed42c5755e7cd596b99ba382daa71a5"
)
SOURCE_MANIFEST_SHA256 = (
    "3f8056843d66e7b875e8f6f8a4d5736c2960e830fe56ccb3e7c6763ff8725e8b"
)
SOURCE_EBOOT_SHA256 = stage_wp1040.EBOOT_SHA256
EBOOT_SHA256 = (
    "c826c935727ceaf3ae668b75f3e4dd26a08db92867aa926a66711765f929ecf8"
)
LINKED_ELF_SHA256 = (
    "44aadb14dcdc5a0954d209487d49514d5f7c7ed9acd20ab4b58473a5ae4fcdb5"
)
OVERLAY_SHA256 = (
    "b63e1acb68795771ac4e6087895fa6894ab160f748f3d95cfb25b9264a6de509"
)
CONFIG_SHA256 = (
    "02688792c49a6eec49bc9a75d5a6d9f667fcf0aab7273dc8c1d293ef5df9014d"
)
EXPECTED_SOURCE_FILES = 387
EXPECTED_STAGE_FILES = 388
EBOOT_PATH = stage_wp1040.EBOOT_PATH
CONFIG_PATH = stage_wp1040.CONFIG_PATH
SESSION_SELECTOR = stage_wp1040.SESSION_SELECTOR
OUTER_TRACE_SENTINEL = stage_wp1040.OUTER_TRACE_SENTINEL
RENDERING_INSERTION_SENTINEL = stage_wp1040.RENDERING_INSERTION_SENTINEL
OBJECTS_INSERT_NPC_SENTINEL = stage_wp1040.SUBSTAGE_SENTINEL
CONSTRUCTION_SENTINEL = Path(
    "USRDIR/openmw/wp1041-npc-animation-construction-layer-trace.enabled"
)
CONSTRUCTION_DATA = (
    b"WP-1041 traces remote-player NpcAnimation allocation and construction layers only.\n"
)
SINGLE_PLAYER_SENTINEL = stage_wp1040.SINGLE_PLAYER_SENTINEL
EXPECTED_SOURCE_SENTINELS = stage_wp1040.EXPECTED_SOURCE_SENTINELS | {
    OBJECTS_INSERT_NPC_SENTINEL.name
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


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1041-linked.elf").resolve(
        strict=True
    )
    overlay = (
        ROOT
        / "overlays/openmw-0.51.0/"
        "wp1041-ps3-npc-animation-construction-layer-trace.patch"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1041 requires the exact accepted WP-1040 result")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1040":
        raise ValueError("WP-1040 source metadata drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1041 requires the exact accepted WP-1040 manifest")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1041 trace EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1041 linked ELF drifted")
    if sha256_file(overlay) != OVERLAY_SHA256:
        raise ValueError("WP-1041 trace overlay drifted")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != EXPECTED_SOURCE_FILES:
        raise ValueError("WP-1040 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1040 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1040 source file drifted: {relative}")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1040 source EBOOT drifted")
    if sha256_file(source_stage / CONFIG_PATH) != CONFIG_SHA256:
        raise ValueError("WP-1040 OpenMW configuration drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != b"tes3mp\n":
        raise ValueError("WP-1040 TES3MP selector drifted")
    for sentinel in (
        OUTER_TRACE_SENTINEL,
        RENDERING_INSERTION_SENTINEL,
        OBJECTS_INSERT_NPC_SENTINEL,
    ):
        if not (source_stage / sentinel).is_file():
            raise ValueError(f"WP-1040 trace sentinel is missing: {sentinel}")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists():
        raise ValueError("WP-1040 unexpectedly contains the single-player sentinel")
    source_sentinels = {
        path.name for path in (source_stage / "USRDIR/openmw").glob("*.enabled")
    }
    if source_sentinels != EXPECTED_SOURCE_SENTINELS:
        raise ValueError("WP-1040 sentinel set drifted")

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
        (stage / CONSTRUCTION_SENTINEL).write_bytes(CONSTRUCTION_DATA)

        enabled_sentinels = {
            path.name for path in (stage / "USRDIR/openmw").glob("*.enabled")
        }
        if enabled_sentinels != EXPECTED_SOURCE_SENTINELS | {
            CONSTRUCTION_SENTINEL.name
        }:
            raise AssertionError("WP-1041 sentinel set drifted")
        if any(
            path.suffix.casefold()
            in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError("WP-1041 free stage contains game content")
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != EXPECTED_STAGE_FILES:
            raise AssertionError(f"WP-1041 stage file count drifted: {stage_files}")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = manifest_dict(source_manifest)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[CONSTRUCTION_SENTINEL.as_posix()] = hashlib.sha256(
            CONSTRUCTION_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1041 differs from WP-1040 beyond the EBOOT and construction sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1041",
            "purpose": (
                "separate raw NpcAnimation storage allocation from Animation, "
                "ActorAnimation, member-initialization, and NpcAnimation-body layers"
            ),
            "source_checkpoint": "b190ab9+WP1041",
            "source_work_package": "WP-1040",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_eboot_sha256": SOURCE_EBOOT_SHA256,
            "source_files": EXPECTED_SOURCE_FILES,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "linked_elf_sha256": LINKED_ELF_SHA256,
            "linked_elf_import_count": 640,
            "overlay_sha256": OVERLAY_SHA256,
            "config_sha256": CONFIG_SHA256,
            "explicit_session_selector": "tes3mp",
            "single_player_sentinel_present": False,
            "outer_trace_sentinel": OUTER_TRACE_SENTINEL.as_posix(),
            "rendering_insertion_trace_sentinel": RENDERING_INSERTION_SENTINEL.as_posix(),
            "objects_insert_npc_trace_sentinel": OBJECTS_INSERT_NPC_SENTINEL.as_posix(),
            "construction_layer_trace_sentinel": CONSTRUCTION_SENTINEL.as_posix(),
            "trace_target_ref_id": "player",
            "trace_target_requires_missing_content_file": True,
            "trace_layers": [
                "raw_storage_allocation",
                "placement_construction",
                "animation_member_initialization",
                "animation_body",
                "animation_time_sources",
                "light_list_callback",
                "animation_base",
                "actor_member_initialization",
                "actor_animation_body",
                "container_store",
                "hidden_item_lights",
                "remove_effects",
                "actor_animation_base",
                "npc_member_initialization",
                "npc_animation_body",
                "npc_record",
                "head_animation_time",
                "weapon_animation_time",
                "part_slots",
                "sound_slots",
                "update_npc_base",
                "npc_animation",
            ],
            "only_payload_changes_from_wp1040": [
                "replace USRDIR/EBOOT.BIN with the trace-only WP1041 image",
                "add USRDIR/openmw/wp1041-npc-animation-construction-layer-trace.enabled",
            ],
            "enabled_sentinels": sorted(enabled_sentinels),
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "initial_cell": "Unknown Shipwreck, Cabin",
            "tes3mp_host": "192.168.7.5",
            "tes3mp_port": 25565,
            "shared_engine_renderer_input_display_content_identical": True,
            "tes3mp_extra_session_network_layer": True,
            "production_behavior_changed": False,
            "diagnostic_trace_only": True,
            "placement_construction_only_when_trace_enabled": True,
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
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.force,
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
