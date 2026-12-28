#!/usr/bin/env python3
"""Stage WP1051 sustained exterior TES3MP actor diagnostics for RPCS3."""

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
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1049-owned-goty-tes3mp-clean-compact-keys-rpcs3-v1"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1051-sustained-exterior-actor-nativepack-v5"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1051-owned-goty-tes3mp-sustained-exterior-actor-rpcs3-v4"
)
DEFAULT_PROFILE = stage_wp1049.DEFAULT_PROFILE
DEFAULT_REFERENCE_AUDIT = stage_wp1049.DEFAULT_REFERENCE_AUDIT
SOURCE_RESULT_SHA256 = (
    "76b9da6d92f148108360983bda4ff436c7c1c782b7df1396d55e7b9b94334acc"
)
SOURCE_MANIFEST_SHA256 = (
    "d3195703d30d956c49e32480388554b90acf2f7b5db7d7f0dac30b7d0350df01"
)
SOURCE_EBOOT_SHA256 = stage_wp1049.EBOOT_SHA256
EBOOT_SHA256 = (
    "c411a166c6559d916887780c573dc8b651a5bc9d1ab96b38ff2ca0c466b52398"
)
LINKED_ELF_SHA256 = (
    "ac97ea2dfc6a43106e6891ef57de6660efed74509a4232c440cb6c44bcdbc50e"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
SESSION_SELECTOR = Path("USRDIR/openmw/session-mode.txt")
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
SUSTAINED_SENTINEL = Path(
    "USRDIR/openmw/wp1051-sustained-actor.enabled"
)
SUSTAINED_SENTINEL_DATA = (
    b"OPENMW_PS3_WP1051_SUSTAINED_ACTOR=1\n"
    b"updates=6\nreadback_pairs=2\ncapture_epochs=1,6\n"
)
SOURCE_PLAYER_NAME_LINE = (
    "tes3mp-player-name=OpenMW PS3 WP-1028 same-EBOOT A8 "
    "finish-disabled control\n"
)
WP1051_PLAYER_NAME_LINE = (
    "tes3mp-player-name=OpenMW PS3 WP-1051 sustained guest\n"
)
SERVER_PASSWORD_LINE = "tes3mp-password=blankpassword\n"
ACCOUNT_PASSWORD_LINE = (
    "tes3mp-account-password=openmw-ps3-wp1051-diagnostic\n"
)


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


def authenticated_config(source: bytes) -> bytes:
    text = source.decode("utf-8")
    if text.count(SOURCE_PLAYER_NAME_LINE) != 1:
        raise ValueError("WP-1051 source player-name line drifted")
    if text.count(SERVER_PASSWORD_LINE) != 1:
        raise ValueError("WP-1051 source server-password line drifted")
    if "tes3mp-account-password=" in text:
        raise ValueError("WP-1051 source already contains account credentials")
    text = text.replace(SOURCE_PLAYER_NAME_LINE, WP1051_PLAYER_NAME_LINE)
    text = text.replace(
        SERVER_PASSWORD_LINE,
        SERVER_PASSWORD_LINE + ACCOUNT_PASSWORD_LINE,
    )
    return text.encode("utf-8")


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(
        strict=True
    )
    new_eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (
        NATIVEPACK_ROOT / "openmw-wp1051-linked.elf"
    ).resolve(strict=True)
    output_root = stage_wp770.validate_output_root(output_root)

    if sha256_file(source_result_path) != SOURCE_RESULT_SHA256:
        raise ValueError("WP-1051 clean WP1049 source result drifted")
    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if source_result.get("work_package") != "WP-1049":
        raise ValueError("WP-1051 source is not WP1049")
    if source_result.get("session") != "tes3mp":
        raise ValueError("WP-1051 source is not the TES3MP stage")
    if source_result.get("deep_trace_sentinels_present") is not False:
        raise ValueError("WP-1051 source retained a deep trace sentinel")
    if source_result.get("compact_quaternion_keys_retained") is not True:
        raise ValueError("WP-1051 source omitted compact quaternion keys")
    if sha256_file(source_manifest) != SOURCE_MANIFEST_SHA256:
        raise ValueError("WP-1051 clean WP1049 manifest drifted")
    if sha256_file(source_stage / EBOOT_PATH) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-1051 clean WP1049 EBOOT drifted")
    if sha256_file(new_eboot) != EBOOT_SHA256:
        raise ValueError("WP-1051 rebuilt EBOOT drifted")
    if sha256_file(linked_elf) != LINKED_ELF_SHA256:
        raise ValueError("WP-1051 sprxlinker ELF drifted")
    if (source_stage / SESSION_SELECTOR).read_bytes() != b"tes3mp\n":
        raise ValueError("WP-1051 TES3MP selector drifted")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists():
        raise ValueError("WP-1051 source unexpectedly selects single-player")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != source_result["stage_files"]:
        raise ValueError("WP-1051 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    config_data = authenticated_config(
        (source_stage / CONFIG_PATH).read_bytes()
    )
    config_sha256 = hashlib.sha256(config_data).hexdigest()
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1051 source file is unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1051 source file drifted: {relative}")
    if SUSTAINED_SENTINEL.as_posix() in source_entries:
        raise ValueError("WP-1051 source already has the sustained sentinel")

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
            source = new_eboot if relative == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            if relative == CONFIG_PATH:
                destination.write_bytes(config_data)
            else:
                shutil.copy2(source, destination)
        sustained_path = stage / SUSTAINED_SENTINEL
        sustained_path.parent.mkdir(parents=True, exist_ok=True)
        sustained_path.write_bytes(SUSTAINED_SENTINEL_DATA)

        stage_files = sum(1 for path in stage.rglob("*") if path.is_file())
        expected_files = int(source_result["stage_files"]) + 1
        if stage_files != expected_files:
            raise AssertionError("WP-1051 stage file count drifted")
        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[CONFIG_PATH.as_posix()] = config_sha256
        expected_entries[SUSTAINED_SENTINEL.as_posix()] = hashlib.sha256(
            SUSTAINED_SENTINEL_DATA
        ).hexdigest()
        if output_entries != expected_entries:
            raise AssertionError(
                "WP-1051 differs from WP1049 beyond EBOOT, credential "
                "config, and one sentinel"
            )
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-1051",
            "purpose": (
                "sustained clean TES3MP exterior actor session with six "
                "applied update epochs and endpoint native framebuffer A/B "
                "pairs at epochs one and six"
            ),
            "source_work_package": "WP-1049",
            "source_result_sha256": SOURCE_RESULT_SHA256,
            "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "source_eboot_sha256": SOURCE_EBOOT_SHA256,
            "source_files": source_result["stage_files"],
            "stage_files": stage_files,
            "payload_manifest_sha256": sha256_file(output_manifest),
            "eboot_sha256": EBOOT_SHA256,
            "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
            "compact_quaternion_keys_retained": True,
            "deep_trace_sentinels_present": False,
            "only_payload_changes_from_wp1049": [
                EBOOT_PATH.as_posix(),
                CONFIG_PATH.as_posix(),
                SUSTAINED_SENTINEL.as_posix(),
            ],
            "explicit_session_selector": "tes3mp",
            "stock_account_gui_credential_configured": True,
            "stock_account_gui_password_logged": False,
            "exterior_sustained_anchor_required": True,
            "expected_update_epochs": 6,
            "native_readback_capture_epochs": [1, 6],
            "expected_native_readback_pairs": 2,
            "owner_content_linked_not_copied": True,
            "owned_content": owned,
            "payload_manifest_excludes_game_content": True,
            "distributable": False,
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
