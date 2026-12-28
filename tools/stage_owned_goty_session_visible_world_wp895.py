#!/usr/bin/env python3
"""Stage paired WP-895 owner-GOTY single-player and TES3MP RPCS3 runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp860
import stage_owned_goty_sound_rpcs3_wp865 as stage_wp870


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp889-v1.69-sdl-gamepad-inventory-blend-rpcs3"
    / "stage"
)
DEFAULT_EBOOT = (
    ROOT
    / "artifacts"
    / "diagnostics"
    / "wp894-session-visible-world-runtime"
    / "EBOOT.BIN"
)
DEFAULT_OUTPUT_ROOT = (
    ROOT
    / "artifacts"
    / "diagnostics"
    / "wp895-owned-goty-session-visible-world-rpcs3"
)
DEFAULT_PROFILE = ROOT / "config" / "content-profile-goty-hardware-v1.json"
DEFAULT_REFERENCE_AUDIT = (
    ROOT / "reports" / "content" / "wp630-local-goty-content-audit-v2.json"
)
SOURCE_EBOOT_SHA256 = (
    "0233b424e2adc0b5dfe7cd2f95bd429898b1bd2b7d99295e0111ee41a2c5aefc"
)
SHARED_EBOOT_SHA256 = (
    "3346f256bdb80fba3cf4f63a781e58c6ecfa0d18558c13e3fc41cebbe69a35ec"
)
EXPECTED_SOURCE_FILES = 353
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
SENTINEL_DATA = b"WP-894 single-player diagnostic selection.\n"
CONFIG_MARKER = "# WP-895 owner-only GOTY paired-session RPCS3 diagnostic."
CONFIG_SUFFIX = (
    stage_wp870.CONFIG_SUFFIX
    .replace(stage_wp870.CONFIG_MARKER, CONFIG_MARKER)
    .replace("OpenMW PS3 WP870", "OpenMW PS3 WP895")
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_source(source_stage: Path) -> list[tuple[str, Path]]:
    manifest = source_stage.parent / "PAYLOAD-SHA256SUMS"
    if not manifest.is_file():
        raise ValueError(f"WP-895 source manifest is missing: {manifest}")
    entries = stage_wp770.parse_manifest(manifest)
    if len(entries) != EXPECTED_SOURCE_FILES:
        raise ValueError(
            f"WP-895 requires {EXPECTED_SOURCE_FILES} signed free-runtime files; "
            f"found {len(entries)}"
        )
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-895 source is missing or unsafe: {relative.as_posix()}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-895 source hash drifted: {relative.as_posix()}")
    if sha256_file(source_stage / "USRDIR/EBOOT.BIN") != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-895 requires the exact signed WP-889 v1.69 free runtime")
    content_extensions = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    included_content = [
        relative.as_posix()
        for _, relative in entries
        if relative.suffix.casefold() in content_extensions
    ]
    if included_content:
        raise ValueError(f"WP-895 free source contains game content: {included_content}")
    return entries


def remove_pair_root(path: Path) -> None:
    for mode in ("single-player", "tes3mp"):
        stage_wp860._remove_output_tree(path / mode)
    for name in ("free-source-single-player", "free-source-tes3mp"):
        candidate = path / name
        if candidate.exists():
            shutil.rmtree(candidate)
    if path.exists():
        shutil.rmtree(path)


def create_free_source(
    source_stage: Path,
    entries: list[tuple[str, Path]],
    eboot: Path,
    destination_root: Path,
    single_player: bool,
) -> int:
    stage = destination_root / "stage"
    stage.mkdir(parents=True)
    for _, relative in entries:
        destination = stage / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_stage / relative, destination)
    shutil.copy2(eboot, stage / "USRDIR/EBOOT.BIN")
    if single_player:
        sentinel = stage / SINGLE_PLAYER_SENTINEL
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(SENTINEL_DATA)
    stage_wp770.write_payload_manifest(stage, destination_root / "PAYLOAD-SHA256SUMS")
    return sum(1 for path in stage.rglob("*") if path.is_file())


def manifest_entries(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def build_stages(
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
    entries = validate_source(source_stage)
    if not eboot.is_file() or sha256_file(eboot) != SHARED_EBOOT_SHA256:
        raise ValueError("WP-895 requires the exact shared WP-894 session EBOOT")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-895 output already exists: {output_root}")
    if building.exists():
        remove_pair_root(building)
    if output_root.exists():
        remove_pair_root(output_root)
    building.mkdir(parents=True)

    mode_results: dict[str, dict[str, object]] = {}
    try:
        for mode in ("single-player", "tes3mp"):
            single_player = mode == "single-player"
            free_source = building / f"free-source-{mode}"
            source_files = create_free_source(
                source_stage, entries, eboot, free_source, single_player
            )
            expected_files = EXPECTED_SOURCE_FILES + int(single_player)
            if source_files != expected_files:
                raise AssertionError(
                    f"WP-895 {mode} free-source count drifted: {source_files}"
                )
            result = stage_wp860.build_stage(
                free_source / "stage",
                building / mode,
                data_root,
                profile_path,
                reference_audit_path,
                False,
                config_suffix=CONFIG_SUFFIX,
                config_marker=CONFIG_MARKER,
                settings_profile=stage_wp870.PS3_SOUND_FLOOR_SETTINGS,
                work_package="WP-895",
                purpose=(
                    "owner-only GOTY paired session-mode start-to-visible-world "
                    "diagnostic in RPCS3"
                ),
                source_work_package="WP-894 shared session-visible-world runtime",
                expected_eboot_sha256=SHARED_EBOOT_SHA256,
                sound_enabled=True,
                sound_disable_scope=None,
                disable_idle_vanity=True,
                expected_source_files=expected_files,
                expected_free_stage_files=stage_wp860.EXPECTED_FREE_STAGE_FILES
                + int(single_player),
                result_metadata={
                    "expected_session_mode": (
                        "SinglePlayer" if single_player else "Tes3mp"
                    ),
                    "single_player_selection_sentinel": single_player,
                    "shared_session_eboot": True,
                    "optional_vanilla_plus_stack_present": False,
                    "certified_vanilla_plus_profile": False,
                },
            )
            mode_results[mode] = {
                "stage": f"{mode}/stage",
                "files": result["free_stage_files"],
                "eboot_bytes": result["eboot_bytes"],
                "eboot_sha256": result["eboot_sha256"],
                "single_player_sentinel": single_player,
                "manifest_sha256": sha256_file(
                    building / mode / "PAYLOAD-SHA256SUMS"
                ),
                "owned_content_tree_sha256": result["owned_content"]["tree_sha256"],
            }

        single_manifest = manifest_entries(
            building / "single-player/PAYLOAD-SHA256SUMS"
        )
        tes3mp_manifest = manifest_entries(building / "tes3mp/PAYLOAD-SHA256SUMS")
        sentinel_digest = single_manifest.pop(SINGLE_PLAYER_SENTINEL.as_posix(), None)
        if sentinel_digest != hashlib.sha256(SENTINEL_DATA).hexdigest():
            raise AssertionError("WP-895 single-player selection sentinel is not exact")
        if single_manifest != tes3mp_manifest:
            raise AssertionError("WP-895 paired owner stages differ beyond the sentinel")
        for entries_by_path in (single_manifest, tes3mp_manifest):
            if any(
                Path(relative).suffix.casefold()
                in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
                for relative in entries_by_path
            ):
                raise AssertionError("WP-895 payload manifest contains game content")

        for name in ("free-source-single-player", "free-source-tes3mp"):
            shutil.rmtree(building / name)
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-895",
            "purpose": "paired owner-GOTY session start-to-visible-world RPCS3 isolation",
            "source_work_package": "WP-889 v1.69 free runtime",
            "source_manifest_files": EXPECTED_SOURCE_FILES,
            "source_eboot_sha256": SOURCE_EBOOT_SHA256,
            "shared_eboot_sha256": SHARED_EBOOT_SHA256,
            "owner_content_profile": profile_path.name,
            "owner_content_reference_audit": reference_audit_path.name,
            "owner_content_linked_not_copied": True,
            "owner_source_paths_included": False,
            "payload_manifests_exclude_game_content": True,
            "contains_bethesda_content_at_runtime": True,
            "distributable": False,
            "rpcs3_only": True,
            "physical_hardware_target": False,
            "optional_vanilla_plus_stack_present": False,
            "certified_vanilla_plus_profile": False,
            "modes": mode_results,
            "only_free_stage_difference": SINGLE_PLAYER_SENTINEL.as_posix(),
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
            remove_pair_root(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit", type=Path, default=DEFAULT_REFERENCE_AUDIT
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stages(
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
