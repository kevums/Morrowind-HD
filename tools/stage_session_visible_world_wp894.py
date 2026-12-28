#!/usr/bin/env python3
"""Stage paired WP-894 single-player and TES3MP generated-world runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp891-v1.71-auto-filter-off-world"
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
    ROOT / "artifacts" / "diagnostics" / "wp894-session-visible-world-rpcs3"
)
SOURCE_EBOOT_SHA256 = (
    "8d273d08f0dc98fa748dc3eb71c6422e2820e1cb5f9b7b7f2d1e6cdd8144ab7c"
)
EXPECTED_SOURCE_FILES = 361
SINGLE_PLAYER_SENTINEL = Path("USRDIR/openmw/wp894-single-player.enabled")
SENTINEL_DATA = b"WP-894 single-player diagnostic selection.\n"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def files_below(root: Path) -> list[Path]:
    return sorted(
        (path for path in root.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(root).as_posix(),
    )


def read_source_manifest(source_stage: Path) -> dict[str, str]:
    manifest_path = source_stage.parent / "PAYLOAD-SHA256SUMS"
    if not manifest_path.is_file():
        raise ValueError(f"WP-891 payload manifest is missing: {manifest_path}")
    entries: dict[str, str] = {}
    for line_number, line in enumerate(
        manifest_path.read_text(encoding="ascii").splitlines(), start=1
    ):
        digest, separator, relative = line.partition("  ./")
        if (
            not separator
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
            or not relative
            or relative.startswith("/")
            or ".." in Path(relative).parts
            or relative in entries
        ):
            raise ValueError(
                f"invalid WP-891 manifest entry at line {line_number}: {line!r}"
            )
        entries[relative] = digest
    return entries


def validate_source(source_stage: Path) -> dict[str, str]:
    if not source_stage.is_dir():
        raise ValueError(f"WP-891 source stage is missing: {source_stage}")
    entries = read_source_manifest(source_stage)
    if len(entries) != EXPECTED_SOURCE_FILES:
        raise ValueError(
            f"WP-894 requires {EXPECTED_SOURCE_FILES} WP-891 files; "
            f"found {len(entries)} manifest entries"
        )
    for relative, expected_hash in entries.items():
        source = source_stage / relative
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"WP-891 manifest source is missing or unsafe: {relative}")
        if sha256_file(source) != expected_hash:
            raise ValueError(f"WP-891 manifest source hash drifted: {relative}")
    source_eboot = source_stage / "USRDIR/EBOOT.BIN"
    if sha256_file(source_eboot) != SOURCE_EBOOT_SHA256:
        raise ValueError("WP-894 requires the exact frozen WP-891 source stage")
    game_files = [
        relative
        for relative in entries
        if Path(relative).suffix.lower()
        in {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
    ]
    if game_files != ["USRDIR/smoke/OpenMWPS3Smoke.omwgame"]:
        raise ValueError(f"WP-894 generated-content inventory drifted: {game_files}")
    if (source_stage / SINGLE_PLAYER_SENTINEL).exists():
        raise ValueError("WP-891 source unexpectedly contains the WP-894 sentinel")
    return entries


def write_manifest(stage: Path, destination: Path) -> dict[str, str]:
    entries = {
        path.relative_to(stage).as_posix(): sha256_file(path)
        for path in files_below(stage)
    }
    destination.write_text(
        "".join(f"{digest}  ./{relative}\n" for relative, digest in entries.items()),
        encoding="ascii",
        newline="\n",
    )
    return entries


def build_stages(
    source_stage: Path, eboot: Path, output_root: Path, force: bool
) -> dict[str, object]:
    source_stage = source_stage.resolve(strict=True)
    eboot = eboot.resolve(strict=True)
    output_root = output_root.resolve(strict=False)
    diagnostics_root = (ROOT / "artifacts" / "diagnostics").resolve(strict=False)
    if diagnostics_root not in output_root.parents:
        raise ValueError(f"WP-894 output must stay below {diagnostics_root}")
    source_entries = validate_source(source_stage)
    if not eboot.is_file() or eboot.stat().st_size == 0:
        raise ValueError(f"WP-894 EBOOT is missing or empty: {eboot}")

    building = output_root.parent / f".{output_root.name}.building"
    if output_root.exists() and not force:
        raise FileExistsError(f"WP-894 output already exists: {output_root}")
    if building.exists():
        shutil.rmtree(building)
    building.mkdir(parents=True)

    eboot_sha256 = sha256_file(eboot)
    modes: dict[str, dict[str, object]] = {}
    try:
        for mode in ("single-player", "tes3mp"):
            mode_root = building / mode
            stage = mode_root / "stage"
            stage.mkdir(parents=True)
            for relative in source_entries:
                source = source_stage / relative
                destination = stage / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            shutil.copy2(eboot, stage / "USRDIR/EBOOT.BIN")
            sentinel = stage / SINGLE_PLAYER_SENTINEL
            if mode == "single-player":
                sentinel.parent.mkdir(parents=True, exist_ok=True)
                sentinel.write_bytes(SENTINEL_DATA)
            manifest = mode_root / "PAYLOAD-SHA256SUMS"
            entries = write_manifest(stage, manifest)
            modes[mode] = {
                "stage": stage.relative_to(building).as_posix(),
                "files": len(entries),
                "eboot_bytes": eboot.stat().st_size,
                "eboot_sha256": eboot_sha256,
                "single_player_sentinel": sentinel.is_file(),
                "manifest_sha256": sha256_file(manifest),
            }

        single_entries = write_manifest(
            building / "single-player/stage",
            building / "single-player/PAYLOAD-SHA256SUMS",
        )
        tes3mp_entries = write_manifest(
            building / "tes3mp/stage", building / "tes3mp/PAYLOAD-SHA256SUMS"
        )
        single_without_sentinel = dict(single_entries)
        sentinel_key = SINGLE_PLAYER_SENTINEL.as_posix()
        sentinel_digest = single_without_sentinel.pop(sentinel_key, None)
        if sentinel_digest != hashlib.sha256(SENTINEL_DATA).hexdigest():
            raise AssertionError("WP-894 single-player sentinel is not exact")
        if single_without_sentinel != tes3mp_entries:
            raise AssertionError("WP-894 paired stages differ beyond the sentinel")

        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": "WP-894",
            "purpose": "paired session-mode start-to-visible-world RPCS3 isolation",
            "source_stage": source_stage.as_posix(),
            "source_wp891_eboot_sha256": SOURCE_EBOOT_SHA256,
            "shared_eboot_sha256": eboot_sha256,
            "generated_content_only": True,
            "physical_hardware_target": False,
            "modes": modes,
            "only_stage_difference": sentinel_key,
        }
        (building / "result.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        if output_root.exists():
            shutil.rmtree(output_root)
        building.replace(output_root)
        return result
    except BaseException:
        if building.exists():
            shutil.rmtree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--eboot", type=Path, default=DEFAULT_EBOOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stages(args.source_stage, args.eboot, args.output_root, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
