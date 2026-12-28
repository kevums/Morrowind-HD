#!/usr/bin/env python3
"""Stage the WP1042 TES3MP updateNpcBase substage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_tes3mp_npc_animation_construction_layer_trace_wp1041 as stage_wp1041


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = stage_wp1041.DEFAULT_OUTPUT_ROOT
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1042-update-npc-base-substage-trace-nativepack-v2"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1042-owned-goty-tes3mp-update-npc-base-substage-trace-rpcs3-v2"
)
DEFAULT_PROFILE = stage_wp1041.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1041.DEFAULT_REFERENCE_AUDIT
SOURCE_RESULT_SHA256 = (
    "b188bf4434aa88150d5ec5e3ca41d47c8b2a5aa373a70efe2d4ff54afb458067"
)
SOURCE_MANIFEST_SHA256 = (
    "f41dd26886ef7911556c140ba8026f396f67dc472e4330202efcf6320ab560e6"
)
SOURCE_EBOOT_SHA256 = stage_wp1041.EBOOT_SHA256
EBOOT_SHA256 = (
    "f0943b1cf8f3e60edcc3dfbe1603b6373d66848717fbc833b6d1dd7668645978"
)
LINKED_ELF_SHA256 = (
    "de58d9a3acb455d0875a1411e18ea67340583ef67acc283adc9a60a9cff7be73"
)
OVERLAY_SHA256 = (
    "5ae46d8a19479c390c5e2c3cce20293745620d4674feb6ba8cc05b7ee855734a"
)
CONFIG_SHA256 = stage_wp1041.CONFIG_SHA256
EXPECTED_SOURCE_FILES = 388
EXPECTED_STAGE_FILES = 389
EBOOT_PATH = stage_wp1041.EBOOT_PATH
CONFIG_PATH = stage_wp1041.CONFIG_PATH
SESSION_SELECTOR = stage_wp1041.SESSION_SELECTOR
OUTER_TRACE_SENTINEL = stage_wp1041.OUTER_TRACE_SENTINEL
RENDERING_INSERTION_SENTINEL = stage_wp1041.RENDERING_INSERTION_SENTINEL
OBJECTS_INSERT_NPC_SENTINEL = stage_wp1041.OBJECTS_INSERT_NPC_SENTINEL
CONSTRUCTION_SENTINEL = stage_wp1041.CONSTRUCTION_SENTINEL
SUBSTAGE_SENTINEL = Path(
    "USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled"
)
SUBSTAGE_DATA = (
    b"WP-1042 traces ordered NpcAnimation::updateNpcBase substages only.\n"
)
SINGLE_PLAYER_SENTINEL = stage_wp1041.SINGLE_PLAYER_SENTINEL
EXPECTED_SOURCE_SENTINELS = stage_wp1041.EXPECTED_SOURCE_SENTINELS | {
    CONSTRUCTION_SENTINEL.name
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
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1042-linked.elf").resolve(
        strict=True
    )
    overlay = (
        ROOT
        / "overlays/openmw-0.51.0/"
        "wp1042-ps3-update-npc-base-substage-trace.patch"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1042 requires the exact accepted WP-1041 stage")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1041":
        raise ValueError("WP-1041 source metadata drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1042 requires the exact WP-1041 manifest")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1042 trace EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1042 linked ELF drifted")
    if sha256_file(overlay) != OVERLAY_SHA256:
        raise ValueError("WP-1042 trace overlay drifted")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != EXPECTED_SOURCE_FILES:
        raise ValueError("WP-1041 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1041 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1041 source file drifted: {relative}")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1041 source EBOOT drifted")
    if sha256_file(source_stage / CONFIG_PATH) != CONFIG_SHA256:
        raise ValueError("WP-1041 OpenMW configuration drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != b"tes3mp\n":
        raise ValueError("WP-1041 TES3MP selector drifted")
    for sentinel in (
        OUTER_TRACE_SENTINEL,
        RENDERING_INSERTION_SENTINEL,
        OBJECTS_INSERT_NPC_SENTINEL,
        CONSTRUCTION_SENTINEL,
    ):
        if not (source_stage / sentinel).is_file():
            raise ValueError(f"WP-1041 trace sentinel is missing: {sentinel}")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists():
        raise ValueError("WP-1041 unexpectedly contains the single-player sentinel")
    source_sentinels = {
        path.name for path in (source_stage / "USRDIR/openmw").glob("*.enabled")
    }
    if source_sentinels != EXPECTED_SOURCE_SENTINELS:
        raise ValueError("WP-1041 sentinel set drifted")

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
        (stage / SUBSTAGE_SENTINEL).write_bytes(SUBSTAGE_DATA)

        enabled_sentinels = {
            path.name for path in (stage / "USRDIR/openmw").glob("*.enabled")
        }
        if enabled_sentinels != EXPECTED_SOURCE_SENTINELS | {
            SUBSTAGE_SENTINEL.name
        }:
            raise AssertionError("WP-1042 sentinel set drifted")
        if any(
            path.suffix.casefold()
            in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
            for path in stage.rglob("*")
            if path.is_file()
        ):
            raise AssertionError("WP-1042 free stage contains game content")
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != EXPECTED_STAGE_FILES:
            raise AssertionError(f"WP-1042 stage file count drifted: {stage_files}")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = manifest_dict(source_manifest)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[SUBSTAGE_SENTINEL.as_posix()] = hashlib.sha256(
            SUBSTAGE_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1042 differs from WP-1041 beyond the EBOOT and substage sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1042",
            "purpose": (
                "identify the exact throwing substage inside "
                "NpcAnimation::updateNpcBase"
            ),
            "source_checkpoint": "d8b5c07+WP1042",
            "source_work_package": "WP-1041",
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
            "update_npc_base_substage_trace_sentinel": SUBSTAGE_SENTINEL.as_posix(),
            "remote_scope_anchor": "before:raw_storage_allocation",
            "trace_substages": [
                "update_npc_base_begin",
                "anim_sources_cleared",
                "parts_removed",
                "actor_records_ready",
                "head_hair_paths_ready",
                "vampire_head_before",
                "vampire_head_ready",
                "default_skeleton_path_before",
                "default_skeleton_path_ready",
                "custom_model_path_ready",
                "base_keyframes_preload_before",
                "base_keyframes_preload_ready",
                "object_root_before",
                "object_root_ready",
                "update_parts_before",
                "update_parts_ready",
                "post_assembly_cache_cleared",
                "base_anim_source_before",
                "base_anim_source_ready",
                "default_anim_source_before",
                "default_anim_source_ready",
                "custom_anim_source_before",
                "custom_anim_source_ready",
                "argonian_anim_source_before",
                "argonian_anim_source_ready",
                "weapon_time_before",
                "weapon_time_ready",
                "update_npc_base_complete",
            ],
            "only_payload_changes_from_wp1041": [
                "replace USRDIR/EBOOT.BIN with the trace-only WP1042 image",
                "add USRDIR/openmw/wp1042-update-npc-base-substage-trace.enabled",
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
