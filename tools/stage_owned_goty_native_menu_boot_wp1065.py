#!/usr/bin/env python3
"""Stage the WP1065 stock OpenMW loading and main-menu boot diagnostic."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_canonical_race_traversal_wp1055 as stage_wp1055
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1063-owned-goty-single-player-footprint-rpcs3-v1"
)
DEFAULT_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1065-owned-goty-native-menu-boot-rpcs3-v2"
)
NATIVEPACK_ROOT = ROOT / (
    "artifacts/diagnostics/wp1065-native-menu-boot-nativepack-v2"
)
SOURCE_RESULT_SHA256 = (
    "ae0aa1a88fd9993804145d453cff56b706c54f67e851515221cb881fda367ea8"
)
SOURCE_MANIFEST_SHA256 = (
    "3425c28b97a64ba0e3e47014259ff4426359c107d3ad2601362f918da6faf74c"
)
SOURCE_EBOOT_SHA256 = (
    "f258491ec95664e05af4cbc2e75dc3d5f21cc336fe185401d1cfa1e2f7cefd98"
)
RAW_OPENMW_SHA256 = (
    "9098c2194a31966499a8754eecbab90fb7e3f44adf51293a8b4ffe28462cebad"
)
LINKED_ELF_SHA256 = (
    "a282d5238e12d4c41f8c961dcf3d505821888d46cc61f2685d55034e194073d6"
)
EBOOT_SHA256 = (
    "0095ea472c726d07f5086d26f9aa69e609c9ea279c68c791d2904c15b3154350"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
REMOVED_DIAGNOSTIC_PATHS = frozenset(
    {
        Path("USRDIR/openmw/session-mode.txt"),
        Path("USRDIR/openmw/wp1053-osk-container-reservation.enabled"),
        Path("USRDIR/openmw/wp1054-canonical-name-commit.enabled"),
        Path("USRDIR/openmw/wp1055-canonical-race-traversal.enabled"),
        Path("USRDIR/openmw/wp1059-canonical-race-selection.enabled"),
        Path("USRDIR/openmw/wp1060-bounded-resource-cache.enabled"),
        Path("USRDIR/openmw/wp1061-canonical-class-choice.enabled"),
        Path("USRDIR/openmw/wp800-native-world-readback.enabled"),
        Path("USRDIR/openmw/wp810-content-memory.enabled"),
        Path("USRDIR/openmw/wp894-single-player.enabled"),
    }
)


def native_menu_config(source: str) -> str:
    """Remove diagnostic starts and make the stock main menu authoritative."""
    lines = [
        line
        for line in source.splitlines()
        if not line.startswith(("start=", "skip-menu=", "new-game="))
    ]
    lines.extend(
        (
            "# WP-1065 native OpenMW loading and main-menu path.",
            "skip-menu=false",
            "new-game=false",
        )
    )
    return "\n".join(lines) + "\n"


def build_stage(
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    force: bool,
) -> dict[str, object]:
    sha256_file = stage_wp1055.sha256_file
    manifest_dict = stage_wp1055.manifest_dict
    stage_wp770 = stage_wp1055.stage_wp770
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    eboot = (NATIVEPACK_ROOT / "EBOOT.BIN").resolve(strict=True)
    linked_elf = (NATIVEPACK_ROOT / "openmw-wp1065-linked.elf").resolve(
        strict=True
    )
    output_root = stage_wp770.validate_output_root(output_root)

    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, SOURCE_EBOOT_SHA256),
        (eboot, EBOOT_SHA256),
        (linked_elf, LINKED_ELF_SHA256),
    ):
        if sha256_file(path) != expected:
            raise ValueError(f"WP-1065 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result["work_package"] == "WP-1063"
        and source_result["explicit_session_selector"] == "single-player"
        and not source_result["network_layer_expected"]
        and source_result["single_player_first_image"]
        and not source_result["tes3mp_session_layer_compiled"]
        and source_result["known_exterior_world_blank_beyond_retained_corridor"]
        and not source_result["physical_hardware_target"]
    ):
        raise ValueError("WP-1065 source stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    if len(entries) != 377:
        raise ValueError("WP-1065 source file count drifted")
    source_entries = manifest_dict(source_manifest)
    source_paths = {Path(relative).as_posix() for _, relative in entries}
    missing_removals = {
        path.as_posix() for path in REMOVED_DIAGNOSTIC_PATHS
    } - source_paths
    if missing_removals:
        raise ValueError(
            "WP-1065 diagnostic removals drifted: "
            + ", ".join(sorted(missing_removals))
        )
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-1065 source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-1065 source file drifted: {relative}")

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
            relative_path = Path(relative)
            if relative_path in REMOVED_DIAGNOSTIC_PATHS:
                continue
            source = eboot if relative_path == EBOOT_PATH else source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        config_path = stage / CONFIG_PATH
        config_path.write_text(
            native_menu_config(config_path.read_text(encoding="utf-8")),
            encoding="utf-8",
        )
        config_text = config_path.read_text(encoding="utf-8")
        if not (
            "skip-menu=false" in config_text
            and "new-game=false" in config_text
            and "start=" not in config_text
        ):
            raise AssertionError("WP-1065 native main-menu config did not pass")

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = {
            relative: digest
            for relative, digest in source_entries.items()
            if Path(relative) not in REMOVED_DIAGNOSTIC_PATHS
        }
        expected_entries[EBOOT_PATH.as_posix()] = EBOOT_SHA256
        expected_entries[CONFIG_PATH.as_posix()] = sha256_file(config_path)
        if output_entries != expected_entries:
            raise AssertionError("WP-1065 payload changes exceeded the boot contract")
        if len(output_entries) != 367:
            raise AssertionError("WP-1065 stage file count drifted")
        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )

        result = dict(source_result)
        result.update(
            {
                "work_package": "WP-1065",
                "purpose": (
                    "replace the visible PS3 selector with a headless saved "
                    "boot profile and make the stock OpenMW loading/main menu "
                    "the first interactive UI"
                ),
                "source_work_package": "WP-1063",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "source_files": 377,
                "stage_files": 367,
                "payload_manifest_sha256": sha256_file(output_manifest),
                "raw_openmw_sha256": RAW_OPENMW_SHA256,
                "sprxlinker_elf_sha256": LINKED_ELF_SHA256,
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": EBOOT_SHA256,
                "linked_imports": 585,
                "explicit_session_selector": "native-main-menu",
                "native_boot_profile": True,
                "blue_selector_presented": False,
                "initial_black_scanout_present": True,
                "openmw_main_menu_authoritative": True,
                "openmw_skip_menu": False,
                "openmw_new_game_automatic": False,
                "skip_main_menu": False,
                "single_player_first_image": True,
                "tes3mp_session_layer_compiled": False,
                "tes3mp_symbols_present": False,
                "network_layer_expected": False,
                "saved_multiplayer_preference_can_autostart": False,
                "diagnostic_route_automation_enabled": False,
                "diagnostic_name_commit_enabled": False,
                "diagnostic_race_traversal_enabled": False,
                "diagnostic_race_selection_enabled": False,
                "diagnostic_class_choice_enabled": False,
                "legacy_diagnostic_program_caches_lazy": True,
                "known_exterior_world_streaming_complete": False,
                "known_exterior_world_blank_beyond_retained_corridor": True,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "owner_content_linked_not_copied": True,
                "payload_manifest_excludes_game_content": True,
                "removed_diagnostic_paths": sorted(
                    path.as_posix() for path in REMOVED_DIAGNOSTIC_PATHS
                ),
                "only_payload_changes_from_wp1063": [
                    EBOOT_PATH.as_posix(),
                    CONFIG_PATH.as_posix(),
                    *sorted(
                        path.as_posix() for path in REMOVED_DIAGNOSTIC_PATHS
                    ),
                ],
                "owned_content": owned,
            }
        )
        (building / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        building.rename(output_root)
        return result
    except Exception:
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
