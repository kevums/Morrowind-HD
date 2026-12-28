#!/usr/bin/env python3
"""Stage a production-like owned-GOTY canonical OpenMW new game for RPCS3."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805
import stage_owned_goty_clean_compact_keys_wp1049 as stage_wp1049


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = Path(
    stage_wp1049.SESSION_SOURCES["single-player"]["default_output"]
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1052-owned-goty-canonical-new-game-rpcs3-v2"
)
DEFAULT_PROFILE = stage_wp1049.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1049.DEFAULT_REFERENCE_AUDIT
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1052-canonical-new-game-nativepack-v1"
)
EBOOT_SHA256 = (
    "e8021e9dc1356180667537e1046853f2f394ab1765746d8f02246b6dc79047c3"
)
SOURCE_RESULT_SHA256 = (
    "19302828d3fe1f8ddc37339a6efe2d1a56fd83a22ddfe2a63154eb36ac8999cd"
)
SOURCE_MANIFEST_SHA256 = (
    "78f967dab074f62d554e7d4b0be3095d6b4c255a4391597acb5b75de9873508f"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
SENTINEL_PATH = Path("USRDIR/openmw/wp1052-canonical-new-game.enabled")
KEEP_SENTINELS = {
    "wp800-native-world-readback.enabled",
    "wp810-content-memory.enabled",
    "wp894-single-player.enabled",
    "wp954-direct-defaults.enabled",
    "wp957-graphics-quality.enabled",
}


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
        raise ValueError("WP-1052 source result drifted")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1052 source manifest drifted")
    if sha256_file(eboot) != EBOOT_SHA256:
        raise ValueError("WP-1052 EBOOT drifted")
    if (source_stage / "USRDIR/openmw/session-mode.txt").read_bytes() != b"single-player\n":
        raise ValueError("WP-1052 source is not explicitly single-player")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 385:
        raise ValueError("WP-1052 source file count drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1052 source file is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1052 source file drifted: {relative}")

    source_sentinels = {
        path.name for path in (source_stage / "USRDIR/openmw").glob("*.enabled")
    }
    if not KEEP_SENTINELS <= source_sentinels:
        raise ValueError("WP-1052 required source sentinels are missing")
    removed_sentinels = sorted(source_sentinels - KEEP_SENTINELS)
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
            if relative.name in removed_sentinels:
                continue
            source = eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        config_path = stage / CONFIG_PATH
        source_config = config_path.read_text(encoding="utf-8")
        filtered = [
            line
            for line in source_config.splitlines()
            if not line.startswith(("start=", "skip-menu=", "new-game="))
        ]
        filtered.extend(
            [
                "",
                "# WP-1052 canonical base-Morrowind new-game path.",
                "skip-menu=true",
                "new-game=true",
            ]
        )
        config_path.write_text(
            "\n".join(filtered) + "\n", encoding="utf-8", newline="\n"
        )
        if "start=" in config_path.read_text(encoding="utf-8"):
            raise AssertionError("WP-1052 retained a forced start cell")
        (stage / SENTINEL_PATH).write_bytes(b"wp1052-canonical-new-game-v1\n")

        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        expected_stage_files = 385 - len(removed_sentinels) + 1
        if stage_files != expected_stage_files:
            raise AssertionError("WP-1052 stage file count drifted")
        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        enabled = sorted(
            path.name for path in (stage / "USRDIR/openmw").glob("*.enabled")
        )
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1052",
            "purpose": "canonical owned-GOTY OpenMW new game without a forced start cell",
            "source_checkpoint": "b70e841+WP1052",
            "source_work_package": "WP-1049",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_files": 385,
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_bytes": (stage / EBOOT_PATH).stat().st_size,
            "eboot_sha256": EBOOT_SHA256,
            "config_sha256": sha256_file(config_path),
            "explicit_session_selector": "single-player",
            "network_layer_expected": False,
            "forced_start_cell_present": False,
            "skip_main_menu": True,
            "normal_new_game_sequence": True,
            "expected_chargen_state": 1,
            "diagnostic_sentinels_removed": removed_sentinels,
            "diagnostic_sentinels_removed_count": len(removed_sentinels),
            "enabled_sentinels": enabled,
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
