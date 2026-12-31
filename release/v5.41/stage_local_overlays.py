#!/usr/bin/env python3
"""Verify and stage 5.41 optional overlays from a local title backup."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil

MANIFEST = Path(__file__).with_name("MODS-ENABLED-OVERLAY-SHA256SUMS")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def paths(backup):
    for row in MANIFEST.read_text(encoding="ascii").splitlines():
        expected, name = row.split("  ", 1)
        relative = PurePosixPath(name)
        if relative.parts[:2] not in {
            ("USRDIR", "userdata"),
            ("USRDIR", "ps3-lowmem"),
        } or ".." in relative.parts or "\\" in name:
            raise ValueError(f"Invalid overlay path in manifest: {name}")
        source = backup.joinpath(*relative.parts).resolve(strict=True)
        if not source.is_relative_to(backup) or digest(source) != expected:
            raise ValueError(f"Overlay missing or different: {name}")
        yield relative, source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="local 5.41 title folder containing USRDIR")
    parser.add_argument("output", type=Path, help="new local directory for verified overlays")
    args = parser.parse_args()
    backup = args.backup.resolve(strict=True)
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(backup):
        parser.error("the output must be a new directory outside the backup")
    try:
        records = list(paths(backup))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    output.mkdir(parents=True)
    for relative, source in records:
        target = output.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f"Staged {len(records)} overlay files in {output}")


if __name__ == "__main__":
    main()
