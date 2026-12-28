#!/usr/bin/env python3
"""Stage the owner-only WP-902 ordinary actor rendering RPCS3 A/B."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_remote_lifecycle_rpcs3_wp897 as stage_wp897
import stage_owned_goty_session_visible_world_wp895 as stage_wp895
import stage_owned_goty_sound_rpcs3_wp865 as stage_wp870


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = stage_wp897.DEFAULT_SOURCE_STAGE
DEFAULT_EBOOT = ROOT / "artifacts/diagnostics/wp902-remote-actor-ordinary-runtime/EBOOT.BIN"
DEFAULT_OUTPUT_ROOT = (
    ROOT / "artifacts/diagnostics/wp902-owned-goty-remote-actor-ordinary-rpcs3"
)
DEFAULT_PROFILE = stage_wp897.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp897.DEFAULT_REFERENCE_AUDIT
EBOOT_SHA256 = "6a0218b3d9cccd357ba8cae5fed4c731f80e103b92af76569cecf6470779ed5d"
AB_SENTINEL_PATH = Path("USRDIR/openmw/wp898-remote-actor-ab.enabled")
RASTER_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp900-remote-actor-preserve-raster.enabled"
)
SOURCE_TEXTURE_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp901-remote-actor-preserve-source-texture.enabled"
)
MATERIAL_SENTINEL_PATH = Path(
    "USRDIR/openmw/wp902-remote-actor-preserve-material.enabled"
)
CONFIG_MARKER = "# WP-902 owner-only ordinary-material actor RPCS3 diagnostic."
CONFIG_SUFFIX = (
    stage_wp870.CONFIG_SUFFIX.replace(stage_wp870.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP870", "OpenMW PS3 WP902")
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_stage(
    source_stage: Path,
    eboot: Path,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    data_root = data_root.resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)
    source_entries = stage_wp895.validate_source(source_stage)
    if not eboot.is_file() or sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-902 requires the exact material diagnostic EBOOT")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-902 output already exists: {output_root}")
    for path in (building, output_root if force else None):
        if path is not None and path.exists():
            stage_wp860._remove_output_tree(path)
    building.mkdir(parents=True)
    free_source = building / "free-source"

    try:
        source_files = stage_wp895.create_free_source(
            source_stage, source_entries, eboot, free_source, False
        )
        if source_files != stage_wp895.EXPECTED_SOURCE_FILES:
            raise AssertionError(f"WP-902 free-source count drifted: {source_files}")
        staged = stage_wp860.build_stage(
            free_source / "stage",
            building / "payload",
            data_root,
            profile_path,
            reference_audit_path,
            False,
            config_suffix=CONFIG_SUFFIX,
            config_marker=CONFIG_MARKER,
            settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
            work_package="WP-902",
            purpose=(
                "owner-only GOTY TES3MP updated-actor ordinary material "
                "texture raster and lighting state"
            ),
            source_work_package="WP-902 remote-actor material runtime",
            expected_eboot_sha256=EBOOT_SHA256,
            sound_enabled=True,
            sound_disable_scope=None,
            disable_idle_vanity=True,
            additional_sentinel_files={
                AB_SENTINEL_PATH: b"schema=1\n",
                RASTER_SENTINEL_PATH: b"schema=1 preserve=depth,cull,alpha\n",
                SOURCE_TEXTURE_SENTINEL_PATH: b"schema=1 preserve=source-texture\n",
                MATERIAL_SENTINEL_PATH: b"schema=1 preserve=material lighting=ordinary\n",
            },
            expected_source_files=stage_wp895.EXPECTED_SOURCE_FILES,
            expected_free_stage_files=stage_wp860.EXPECTED_FREE_STAGE_FILES,
            result_metadata={
                "expected_session_mode": "Tes3mp",
                "single_player_selection_sentinel": False,
                "stock_protocol_remote_peer_required": True,
                "remote_actor_lifecycle_required": True,
                "remote_actor_framebuffer_ab_required": True,
                "remote_actor_resolved_raster_state_required": True,
                "remote_actor_source_texture_required": True,
                "remote_actor_source_material_required": True,
                "remote_actor_ordinary_lighting_required": True,
                "ordinary_world_lit_visibility_claimed": False,
                "optional_vanilla_plus_stack_present": False,
                "certified_vanilla_plus_profile": False,
            },
        )
        payload_root = building / "payload"
        for child in tuple(payload_root.iterdir()):
            os.replace(child, building / child.name)
        payload_root.rmdir()
        shutil.rmtree(free_source)

        manifest_entries = stage_wp770.parse_manifest(
            building / "PAYLOAD-SHA256SUMS"
        )
        content_extensions = {
            ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"
        }
        if any(
            relative.suffix.casefold() in content_extensions
            for _, relative in manifest_entries
        ):
            raise AssertionError("WP-902 payload manifest contains game content")

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-902",
            "purpose": "owner-GOTY remote-actor ordinary-material A/B isolation",
            "source_work_package": "WP-889 v1.69 free runtime",
            "source_manifest_files": stage_wp895.EXPECTED_SOURCE_FILES,
            "source_eboot_sha256": stage_wp895.SOURCE_EBOOT_SHA256,
            "eboot_sha256": EBOOT_SHA256,
            "eboot_bytes": staged["eboot_bytes"],
            "stage": "stage",
            "stage_files": staged["free_stage_files"],
            "payload_manifest_sha256": sha256_file(
                building / "PAYLOAD-SHA256SUMS"
            ),
            "owner_content_profile": profile_path.name,
            "owner_content_reference_audit": reference_audit_path.name,
            "owner_content_linked_not_copied": True,
            "owner_source_paths_included": False,
            "payload_manifest_excludes_game_content": True,
            "contains_bethesda_content_at_runtime": True,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "expected_session_mode": "Tes3mp",
            "remote_actor_resolved_raster_state_required": True,
            "remote_actor_source_texture_required": True,
            "remote_actor_source_material_required": True,
            "remote_actor_ordinary_lighting_required": True,
            "ordinary_world_lit_visibility_claimed": False,
            "owned_content_tree_sha256": staged["owned_content"]["tree_sha256"],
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
            stage_wp860._remove_output_tree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(
        args.source_stage,
        args.eboot,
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
