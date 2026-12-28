#!/usr/bin/env python3
"""Stage canonical owned-GOTY single-player chargen with the WP1053 OSK repair."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/wp1052-owned-goty-canonical-new-game-rpcs3-v2"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1053-owned-goty-canonical-chargen-rpcs3-v3"
)
NATIVEPACK_ROOT = ROOT / "artifacts/diagnostics/wp1053-osk-reservation-nativepack-v2"
SOURCE_RESULT_SHA256 = (
    "546c98ce9d0c55ba2ba9597a40185c2511382ef47b37518f2d37157c60756e3a"
)
SOURCE_MANIFEST_SHA256 = (
    "bbfcb9074802fdb0cce02a772a8e566692110801d96c9eb9a8acec55bc45c6a4"
)
EBOOT_SHA256 = (
    "5d0837caa8148d1e9be0f776e448096c8dd4551dda5246841a5fe46333ff9831"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
SENTINEL_PATH = Path("USRDIR/openmw/wp1053-osk-container-reservation.enabled")
DELAYED_READBACK_SENTINEL = Path(
    "USRDIR/openmw/wp1052-canonical-new-game.enabled"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1053 source result drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1053 source manifest drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1053 EBOOT drifted")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 372:
        raise ValueError("WP-1053 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1053 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1053 source file drifted: {relative}")

    config = (source_stage / stage_wp1052.CONFIG_PATH).read_text(encoding="utf-8")
    if "skip-menu=true" not in config or "new-game=true" not in config:
        raise ValueError("WP-1053 source is not canonical New Game")
    if "start=" in config:
        raise ValueError("WP-1053 source retained a forced cell")
    if (source_stage / "USRDIR/openmw/session-mode.txt").read_bytes() != b"single-player\n":
        raise ValueError("WP-1053 source is not explicitly single-player")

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
            if relative == DELAYED_READBACK_SENTINEL:
                continue
            source = eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        (stage / SENTINEL_PATH).write_bytes(b"wp1053-osk-container-reservation-v1\n")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        if stage_files != 372:
            raise AssertionError("WP-1053 stage file count drifted")
        stage_wp805.create_directory_link(data_root, stage / stage_wp805.CONTENT_LINK)

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1053",
            "purpose": "canonical single-player chargen with a bounded early reusable OSK memory container",
            "source_checkpoint": "01ebbcb+WP1053",
            "source_work_package": "WP-1052",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": 372,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "explicit_session_selector": "single-player",
            "network_layer_expected": False,
            "forced_start_cell_present": False,
            "skip_main_menu": True,
            "normal_new_game_sequence": True,
            "early_osk_container_reservation_expected": True,
            "osk_container_bytes": 2 * 1024 * 1024,
            "osk_container_hardware_minimum_proven": False,
            "osk_container_reused_until_sdl_shutdown": True,
            "wp1052_delayed_readback_removed": True,
            "ordinary_wp800_immediate_readback_retained": True,
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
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
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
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
