#!/usr/bin/env python3
"""Stage the exact WP-760 EBOOT with a legal record-empty content fixture."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path, PurePosixPath

import create_minimal_omwgame


ROOT = Path(__file__).resolve().parents[1]
DIAGNOSTICS_ROOT = ROOT / "artifacts" / "diagnostics"
DEFAULT_SOURCE_STAGE = (
    ROOT
    / "artifacts"
    / "updates"
    / "wp760-v1.21-early-pthread-init-rpcs3"
    / "stage"
)
DEFAULT_OUTPUT_ROOT = DIAGNOSTICS_ROOT / "wp770-minimal-content-rpcs3"
EXPECTED_SOURCE_FILES = 353
EXPECTED_EBOOT_SHA256 = (
    "2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c"
)
EXPECTED_FIXTURE_SHA256 = (
    "d3b4810107de94d9cd5cb7fff558b04b8d060456d3dbf82c3771d77cf97e3093"
)
MANIFEST_LINE = re.compile(r"^([0-9a-f]{64})  \./(.+)$")
CONFIG_SUFFIX = """

# WP-770 RPCS3-only legal engine-entry diagnostic.
# This minimal bootstrap-record fixture is not distributable game content.
data="/app_home/smoke"
content=OpenMWPS3Smoke.omwgame
tes3mp-host=127.0.0.1
tes3mp-port=25565
tes3mp-player-name=OpenMW PS3 WP770
tes3mp-password=blankpassword
tes3mp-data-file=Morrowind.esm|7B6AF5B9
tes3mp-data-file=Tribunal.esm|F481F334
tes3mp-data-file=Bloodmoon.esm|43DD2132
"""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_relative_manifest_path(value: str) -> Path:
    if "\\" in value:
        raise ValueError(f"manifest path uses a backslash: {value}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(
        part in ("", ".", "..") for part in path.parts
    ):
        raise ValueError(f"unsafe manifest path: {value}")
    return Path(*path.parts)


def parse_manifest(path: Path) -> list[tuple[str, Path]]:
    entries: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = MANIFEST_LINE.fullmatch(line)
        if not match:
            raise ValueError(f"invalid manifest line {number}: {line!r}")
        relative = validate_relative_manifest_path(match.group(2))
        if relative in seen:
            raise ValueError(f"duplicate manifest path: {relative.as_posix()}")
        seen.add(relative)
        entries.append((match.group(1), relative))
    return entries


def append_diagnostic_config(
    config: Path,
    *,
    config_suffix: str = CONFIG_SUFFIX,
    marker: str = "# WP-770 RPCS3-only legal engine-entry diagnostic.",
) -> None:
    original = config.read_text(encoding="utf-8")
    if marker in original:
        work_package = marker.removeprefix("# ").split()[0]
        raise ValueError(
            f"{work_package} diagnostic config block is already present"
        )
    config.write_text(
        original.rstrip("\r\n") + config_suffix,
        encoding="utf-8",
        newline="\n",
    )


def validate_output_root(output_root: Path) -> Path:
    diagnostics_root = DIAGNOSTICS_ROOT.resolve()
    resolved = output_root.resolve()
    try:
        relative = resolved.relative_to(diagnostics_root)
    except ValueError as error:
        raise ValueError(
            f"output must stay below diagnostics root: {diagnostics_root}"
        ) from error
    if not relative.parts:
        raise ValueError("output may not be the diagnostics root itself")
    return resolved


def write_payload_manifest(stage: Path, output: Path) -> None:
    lines = []
    for path in sorted(
        (candidate for candidate in stage.rglob("*") if candidate.is_file()),
        key=lambda candidate: candidate.relative_to(stage).as_posix(),
    ):
        relative = path.relative_to(stage).as_posix()
        lines.append(f"{sha256_file(path)}  ./{relative}\n")
    output.write_text("".join(lines), encoding="utf-8", newline="\n")


def build_stage(
    source_stage: Path,
    output_root: Path,
    force: bool,
    *,
    work_package: str = "WP-770",
    purpose: str = "RPCS3-only legal minimal bootstrap-record content diagnostic",
    config_suffix: str = CONFIG_SUFFIX,
    config_marker: str = "# WP-770 RPCS3-only legal engine-entry diagnostic.",
    fixture_data: bytes | None = None,
    expected_fixture_sha256: str = EXPECTED_FIXTURE_SHA256,
    expected_eboot_sha256: str = EXPECTED_EBOOT_SHA256,
    expected_source_files: int = EXPECTED_SOURCE_FILES,
    additional_files: dict[str, bytes] | None = None,
    result_extra: dict[str, object] | None = None,
) -> dict[str, object]:
    source_stage = source_stage.resolve()
    output_root = validate_output_root(output_root)
    source_manifest = source_stage.parent / "PAYLOAD-SHA256SUMS"
    if not source_stage.is_dir() or not source_manifest.is_file():
        raise ValueError(f"tested WP-760 stage or manifest is missing: {source_stage}")
    entries = parse_manifest(source_manifest)
    if len(entries) != expected_source_files:
        raise ValueError(
            f"tested manifest must contain {expected_source_files} files: "
            f"{len(entries)}"
        )
    if any(candidate.is_symlink() for candidate in source_stage.rglob("*")):
        raise ValueError("tested WP-760 stage contains a symlink")
    for expected_hash, relative in entries:
        source = source_stage / relative
        if not source.is_file():
            raise ValueError(f"tested payload file is missing: {relative.as_posix()}")
        actual_hash = sha256_file(source)
        if actual_hash != expected_hash:
            raise ValueError(
                f"tested payload hash mismatch for {relative.as_posix()}: "
                f"expected={expected_hash} actual={actual_hash}"
            )
    source_eboot = source_stage / "USRDIR" / "EBOOT.BIN"
    actual_eboot_hash = sha256_file(source_eboot)
    if actual_eboot_hash != expected_eboot_sha256:
        raise ValueError(
            f"{work_package} requires the exact RPCS3-passed EBOOT: "
            f"expected={expected_eboot_sha256} actual={actual_eboot_hash}"
        )

    building = output_root.parent / f".{output_root.name}.building"
    for candidate in (output_root, building):
        if candidate.exists():
            if not force:
                raise ValueError(f"output already exists (use --force): {candidate}")
            shutil.rmtree(candidate)
    stage = building / "stage"
    stage.mkdir(parents=True)
    try:
        for _, relative in entries:
            source = source_stage / relative
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        config = stage / "USRDIR" / "openmw" / "openmw.cfg"
        append_diagnostic_config(
            config, config_suffix=config_suffix, marker=config_marker
        )
        fixture = stage / "USRDIR" / "smoke" / "OpenMWPS3Smoke.omwgame"
        fixture.parent.mkdir(parents=True)
        if fixture_data is None:
            fixture_data = create_minimal_omwgame.build_minimal_omwgame(
                "OpenMW PS3",
                "Legal engine-entry diagnostic; no Bethesda content.",
            )
        create_minimal_omwgame.parse_minimal_omwgame(fixture_data)
        fixture.write_bytes(fixture_data)
        actual_fixture_hash = sha256_file(fixture)
        if actual_fixture_hash != expected_fixture_sha256:
            raise AssertionError(
                "fixture hash drifted: "
                f"expected={expected_fixture_sha256} actual={actual_fixture_hash}"
            )
        for relative_text, file_data in (additional_files or {}).items():
            relative = validate_relative_manifest_path(relative_text)
            destination = stage / relative
            if destination.exists():
                raise ValueError(
                    f"additional file collides with staged payload: {relative_text}"
                )
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(file_data)
        staged_eboot_hash = sha256_file(stage / "USRDIR" / "EBOOT.BIN")
        if staged_eboot_hash != expected_eboot_sha256:
            raise AssertionError("staged EBOOT hash drifted during copy")
        staged_files = sum(1 for path in stage.rglob("*") if path.is_file())
        expected_staged_files = (
            expected_source_files + 1 + len(additional_files or {})
        )
        if staged_files != expected_staged_files:
            raise AssertionError(f"unexpected staged file count: {staged_files}")

        write_payload_manifest(stage, building / "PAYLOAD-SHA256SUMS")
        result: dict[str, object] = {
            "schema_version": 1,
            "work_package": work_package,
            "purpose": purpose,
            "distributable": False,
            "source_stage": str(source_stage),
            "source_manifest": str(source_manifest),
            "source_manifest_files": len(entries),
            "output_root": str(output_root),
            "stage": str(output_root / "stage"),
            "stage_files": staged_files,
            "eboot_sha256": staged_eboot_hash,
            "fixture": "USRDIR/smoke/OpenMWPS3Smoke.omwgame",
            "fixture_bytes": len(fixture_data),
            "fixture_sha256": actual_fixture_hash,
        }
        if result_extra:
            result.update(result_extra)
        (building / "STAGE-VERIFICATION.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(building, output_root)
        return result
    except BaseException:
        if building.exists():
            shutil.rmtree(building)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-stage", type=Path, default=DEFAULT_SOURCE_STAGE)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    result = build_stage(args.source_stage, args.output_root, args.force)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
