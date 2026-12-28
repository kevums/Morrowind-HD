#!/usr/bin/env python3
"""Stage current-renderer save-fixture and native-menu Load diagnostics."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import stage_minimal_content_rpcs3_wp770 as stage_wp770
import stage_owned_goty_canonical_new_game_wp1052 as stage_wp1052
import stage_owned_goty_native_world_rpcs3_wp805 as stage_wp805


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / (
    "artifacts/diagnostics/"
    "wp1141-owned-base-morrowind-atmosphere-fade-release-rpcs3-v1"
)
DEFAULT_FIXTURE_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1142-owned-base-morrowind-save-fixture-rpcs3-v1"
)
DEFAULT_MENU_OUTPUT_ROOT = ROOT / (
    "artifacts/diagnostics/wp1142-owned-base-morrowind-native-menu-load-rpcs3-v1"
)
SOURCE_RESULT_SHA256 = (
    "0d4ae002cfc9959588d568f2fc6df581003e9e6aab4a338dda57b4555f2bcb14"
)
SOURCE_MANIFEST_SHA256 = (
    "fbdfc38bc0f57993f42909a5843a8b8f520ca667810f356d44385009aec12012"
)
EBOOT_SHA256 = (
    "e8217e05f677c87e73b38dd0154a7daaf9d762dab66341ba9ed1c84946110709"
)
EBOOT_PATH = Path("USRDIR/EBOOT.BIN")
CONFIG_PATH = Path("USRDIR/openmw/openmw.cfg")
AUTOSAVE_SENTINEL = Path("USRDIR/openmw/wp899-autosave-mipmap.enabled")
AUTOSAVE_SENTINEL_DATA = (
    b"WP-1142 current-renderer base-Morrowind save fixture.\n"
)
SAVE_PATH = Path("USRDIR/userdata/openmw/saves/player/Autosave.omwsave")

# Remove only input routes and capture policies that would drive the game after
# boot. Renderer repair sentinels remain identical to WP-1141 so Load is tested
# against the promoted current image rather than a different rendering profile.
MENU_ROUTE_REMOVALS = frozenset(
    {
        Path("USRDIR/openmw/session-mode.txt"),
        Path("USRDIR/openmw/wp1054-canonical-name-commit.enabled"),
        Path("USRDIR/openmw/wp1055-canonical-race-traversal.enabled"),
        Path("USRDIR/openmw/wp1059-canonical-race-selection.enabled"),
        Path("USRDIR/openmw/wp1061-canonical-class-choice.enabled"),
        Path("USRDIR/openmw/wp1090-populated-exterior.enabled"),
        Path("USRDIR/openmw/wp1091-wide-seyda-neen-readback.enabled"),
        Path("USRDIR/openmw/wp1092-seyda-neen-panorama.enabled"),
        Path("USRDIR/openmw/wp1095-terrain-base-output-trace.enabled"),
        Path("USRDIR/openmw/wp1117-wide-horizon-visible-scenery.enabled"),
        Path("USRDIR/openmw/wp1121-wide-exterior-marsh-view.enabled"),
        Path("USRDIR/openmw/wp1128-tree-native-submission.enabled"),
        Path("USRDIR/openmw/wp810-content-memory.enabled"),
        Path("USRDIR/openmw/wp961-door-activation.enabled"),
        Path("USRDIR/openmw/wp981-perspective-worldlit-census.enabled"),
    }
)


def manifest_dict(path: Path) -> dict[str, str]:
    return {
        relative.as_posix(): digest
        for digest, relative in stage_wp770.parse_manifest(path)
    }


def native_menu_config(source: str) -> str:
    """Make the authentic OpenMW title menu authoritative."""
    lines = [
        line
        for line in source.splitlines()
        if not line.startswith(("start=", "skip-menu=", "new-game="))
    ]
    lines.extend(
        (
            "",
            "# WP-1142 current-renderer native-menu Load gate.",
            "skip-menu=false",
            "new-game=false",
        )
    )
    return "\n".join(lines) + "\n"


def fixture_config(source: str) -> str:
    """Create a saveable post-chargen fixture without claiming normal play."""
    lines = [
        line
        for line in source.splitlines()
        if not line.startswith(("start=", "skip-menu=", "new-game="))
    ]
    lines.extend(
        (
            "",
            "# WP-1142 saveable base-Morrowind fixture only.",
            "start=Unknown Shipwreck, Cabin",
            "skip-menu=true",
            "new-game=false",
        )
    )
    return "\n".join(lines) + "\n"


def _verified_source(
    data_root: Path, profile_path: Path, reference_audit_path: Path
) -> tuple[Path, dict[str, object], list[tuple[str, Path]], dict[str, str], dict[str, object]]:
    source_stage = (SOURCE_ROOT / "stage").resolve(strict=True)
    source_result_path = (SOURCE_ROOT / "result.json").resolve(strict=True)
    source_manifest = (SOURCE_ROOT / "PAYLOAD-SHA256SUMS").resolve(strict=True)
    for path, expected in (
        (source_result_path, SOURCE_RESULT_SHA256),
        (source_manifest, SOURCE_MANIFEST_SHA256),
        (source_stage / EBOOT_PATH, EBOOT_SHA256),
    ):
        if stage_wp770.sha256_file(path) != expected:
            raise ValueError(f"WP-1142 input drifted: {path}")

    source_result = json.loads(source_result_path.read_text(encoding="utf-8"))
    if not (
        source_result.get("work_package") == "WP-1141"
        and source_result.get("base_morrowind_only") is True
        and source_result.get("wp1141_atmosphere_fade_release_default") is True
        and source_result.get("wp1141_enable_sentinel_absent") is True
        and source_result.get("eboot_sha256") == EBOOT_SHA256
        and source_result.get("physical_hardware_target") is False
    ):
        raise ValueError("WP-1142 source-stage contract did not pass")

    entries = stage_wp770.parse_manifest(source_manifest)
    source_entries = manifest_dict(source_manifest)
    if (
        len(entries) != 395
        or AUTOSAVE_SENTINEL.as_posix() in source_entries
        or SAVE_PATH.as_posix() in source_entries
        or not MENU_ROUTE_REMOVALS.issubset(
            {Path(path) for path in source_entries}
        )
    ):
        raise ValueError("WP-1142 source manifest shape drifted")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if (
            not source.is_file()
            or source.is_symlink()
            or stage_wp770.sha256_file(source) != expected_hash
        ):
            raise ValueError(f"WP-1142 source file drifted: {relative}")

    owned = stage_wp805.verify_owned_content(
        data_root.resolve(strict=True),
        profile_path.resolve(strict=True),
        reference_audit_path.resolve(strict=True),
    )
    return source_stage, source_result, entries, source_entries, owned


def build_stage(
    mode: str,
    output_root: Path,
    data_root: Path,
    profile_path: Path,
    reference_audit_path: Path,
    fixture_save: Path | None,
    force: bool,
) -> dict[str, object]:
    if mode not in {"fixture", "menu"}:
        raise ValueError(f"Unsupported WP-1142 mode: {mode}")
    if mode == "menu" and fixture_save is None:
        raise ValueError("WP-1142 menu mode requires --fixture-save")

    output_root = stage_wp770.validate_output_root(output_root)
    source_stage, source_result, entries, source_entries, owned = _verified_source(
        data_root, profile_path, reference_audit_path
    )
    verified_save = (
        fixture_save.resolve(strict=True) if fixture_save is not None else None
    )
    if verified_save is not None and (
        not verified_save.is_file()
        or verified_save.suffix.lower() != ".omwsave"
        or verified_save.stat().st_size < 1024
    ):
        raise ValueError("WP-1142 fixture save is missing or implausibly small")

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
            if relative in MENU_ROUTE_REMOVALS:
                continue
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        if mode == "fixture":
            config = stage / CONFIG_PATH
            config.write_text(
                fixture_config(config.read_text(encoding="utf-8")),
                encoding="utf-8",
            )
            sentinel = stage / AUTOSAVE_SENTINEL
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_bytes(AUTOSAVE_SENTINEL_DATA)
        else:
            assert verified_save is not None
            config = stage / CONFIG_PATH
            config.write_text(
                native_menu_config(config.read_text(encoding="utf-8")),
                encoding="utf-8",
            )
            save = stage / SAVE_PATH
            save.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(verified_save, save)

        output_manifest = building / "PAYLOAD-SHA256SUMS"
        stage_wp770.write_payload_manifest(stage, output_manifest)
        output_entries = manifest_dict(output_manifest)
        expected_entries = dict(source_entries)
        for path in MENU_ROUTE_REMOVALS:
            del expected_entries[path.as_posix()]
        expected_entries[CONFIG_PATH.as_posix()] = stage_wp770.sha256_file(
            stage / CONFIG_PATH
        )
        if mode == "fixture":
            expected_entries[AUTOSAVE_SENTINEL.as_posix()] = (
                stage_wp770.sha256_file(stage / AUTOSAVE_SENTINEL)
            )
        else:
            expected_entries[SAVE_PATH.as_posix()] = stage_wp770.sha256_file(
                stage / SAVE_PATH
            )
        if output_entries != expected_entries:
            raise AssertionError("WP-1142 payload changes exceeded the staged contract")

        stage_wp805.create_directory_link(
            data_root, stage / stage_wp805.CONTENT_LINK
        )
        result = dict(source_result)
        result.update(
            {
                "work_package": (
                    "WP-1142-SAVE-FIXTURE"
                    if mode == "fixture"
                    else "WP-1142-NATIVE-MENU-LOAD"
                ),
                "purpose": (
                    "produce a base-Morrowind save with the current WP-1141 image"
                    if mode == "fixture"
                    else "select Load from the authentic OpenMW title menu and reconstruct the WP-1142 save"
                ),
                "source_stage_work_package": "WP-1141",
                "source_result_sha256": SOURCE_RESULT_SHA256,
                "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
                "stage_mode": mode,
                "stage_files": len(output_entries),
                "payload_manifest_sha256": stage_wp770.sha256_file(
                    output_manifest
                ),
                "eboot_sha256": EBOOT_SHA256,
                "same_eboot_as_wp1141": True,
                "base_morrowind_only": True,
                "single_player_first": True,
                "tes3mp_session_layer_compiled": False,
                "network_layer_expected": False,
                "wp1141_atmosphere_fade_release_default": True,
                "wp1141_enable_sentinel_absent": True,
                "autosave_fixture_sentinel_present": mode == "fixture",
                "autosave_fixture_path": SAVE_PATH.as_posix(),
                "fixture_forced_start_cell": (
                    "Unknown Shipwreck, Cabin" if mode == "fixture" else ""
                ),
                "fixture_bypasses_character_creation": mode == "fixture",
                "normal_new_game_sequence": mode == "menu",
                "openmw_main_menu_authoritative": mode == "menu",
                "openmw_skip_menu": mode != "menu",
                "openmw_new_game_automatic": mode != "menu",
                "legacy_blue_selector_presented": False,
                "menu_route_automation_removed": True,
                "menu_route_removed_paths": sorted(
                    path.as_posix() for path in MENU_ROUTE_REMOVALS
                ),
                "fixture_save_bytes": (
                    verified_save.stat().st_size
                    if verified_save is not None
                    else 0
                ),
                "fixture_save_sha256": (
                    stage_wp770.sha256_file(verified_save)
                    if verified_save is not None
                    else ""
                ),
                "diagnostic_only": True,
                "release_behavior_changed": False,
                "physical_hardware_target": False,
                "physical_ps3_evidence": False,
                "rpcs3_only": True,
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
    parser.add_argument("--mode", choices=("fixture", "menu"), required=True)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--fixture-save", type=Path)
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=stage_wp1052.DEFAULT_PROFILE)
    parser.add_argument(
        "--reference-audit",
        type=Path,
        default=stage_wp1052.DEFAULT_REFERENCE_AUDIT,
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    output_root = args.output_root or (
        DEFAULT_FIXTURE_OUTPUT_ROOT
        if args.mode == "fixture"
        else DEFAULT_MENU_OUTPUT_ROOT
    )
    result = build_stage(
        args.mode,
        output_root,
        args.data_root,
        args.profile,
        args.reference_audit,
        args.fixture_save,
        args.force,
    )
    print(
        f"WP1142_STAGE_COMPLETE mode={args.mode} "
        f"output={output_root.resolve()} "
        f"files={result['stage_files']} "
        f"manifest={result['payload_manifest_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
