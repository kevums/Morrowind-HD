#!/usr/bin/env python3
"""Verify the exact external PS3 toolchain selected by WP-010."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def first_line(command: list[str]) -> str:
    result = subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE)
    return result.stdout.splitlines()[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--host-tools", type=Path)
    args = parser.parse_args()

    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    root = args.root.resolve()
    ppu_bin = root / "ppu" / "bin"
    compiler = ppu_bin / "ppu-g++"
    linker = ppu_bin / "ppu-ld"
    if not compiler.is_file() or not linker.is_file():
        raise SystemExit(f"missing PPU tools below {ppu_bin}")

    compiler_line = first_line([str(compiler), "--version"])
    linker_line = first_line([str(linker), "--version"])
    expected_compiler = lock["components"]["ppu_gcc"]["version"]
    expected_binutils = lock["components"]["ppu_binutils"]["version"]
    if expected_compiler not in compiler_line:
        raise SystemExit(f"compiler mismatch: {compiler_line!r}")
    if expected_binutils not in linker_line:
        raise SystemExit(f"linker mismatch: {linker_line!r}")

    verified_files: dict[str, str] = {}
    for relative, expected_hash in lock["fingerprints"].items():
        candidate = root / relative
        if not candidate.is_file():
            raise SystemExit(f"missing locked toolchain file: {candidate}")
        actual_hash = sha256(candidate)
        if actual_hash != expected_hash:
            raise SystemExit(
                f"toolchain fingerprint mismatch for {relative}: "
                f"expected {expected_hash}, got {actual_hash}"
            )
        verified_files[relative] = actual_hash

    verified_host_tools: dict[str, str] | None = None
    if args.host_tools:
        host_root = args.host_tools.resolve()
        verified_host_tools = {}
        for relative, expected_hash in lock["host_packaging_tools"]["fingerprints"].items():
            candidate = host_root / relative
            if not candidate.is_file():
                raise SystemExit(f"missing locked host packaging tool: {candidate}")
            actual_hash = sha256(candidate)
            if actual_hash != expected_hash:
                raise SystemExit(
                    f"host-tool fingerprint mismatch for {relative}: "
                    f"expected {expected_hash}, got {actual_hash}"
                )
            verified_host_tools[relative] = actual_hash

    archive_result = None
    if args.archive:
        expected_hash = lock["distribution"]["sha256"]
        actual_hash = sha256(args.archive)
        if actual_hash != expected_hash:
            raise SystemExit(
                f"toolchain archive SHA-256 mismatch: expected {expected_hash}, got {actual_hash}"
            )
        archive_result = actual_hash

    print(json.dumps({
        "root": str(root),
        "compiler": compiler_line,
        "linker": linker_line,
        "archive_sha256": archive_result,
        "verified_toolchain_files": len(verified_files),
        "verified_host_tool_files": len(verified_host_tools or {}),
        "status": "verified",
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
