#!/usr/bin/env python3
"""Verify a raw PS3 PKG inventory using the pinned host tool's structures/cipher."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path, PurePosixPath
from types import ModuleType


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_host_pkg(host_tools: Path) -> ModuleType:
    host_tools = host_tools.resolve(strict=True)
    source = host_tools / "pkg.py"
    if not source.is_file():
        raise ValueError(f"pinned host pkg.py is missing: {source}")
    sys.path.insert(0, str(host_tools))
    spec = importlib.util.spec_from_file_location("openmw_ps3_pinned_pkg", source)
    if spec is None or spec.loader is None:
        raise ValueError("cannot load pinned host pkg.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def safe_package_path(value: str) -> str:
    if not isinstance(value, str) or not value.startswith("/"):
        raise ValueError(f"unsafe package path: {value!r}")
    path = PurePosixPath(value)
    if any(part in {"", ".", ".."} for part in path.parts[1:]):
        raise ValueError(f"unsafe package path: {value!r}")
    return value


def canonical_package_path(value: str) -> str:
    """Return a PKG inventory path in absolute display form."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"unsafe package path: {value!r}")
    return safe_package_path(value if value.startswith("/") else f"/{value}")


def verify_expectations(
    paths: set[str], expected_paths: list[str], forbidden_paths: list[str]
) -> None:
    expected_paths = [safe_package_path(path) for path in expected_paths]
    forbidden_paths = [safe_package_path(path) for path in forbidden_paths]
    missing = [path for path in expected_paths if path not in paths]
    forbidden = [path for path in forbidden_paths if path in paths]
    if missing:
        raise ValueError("raw package is missing expected paths: " + ", ".join(missing))
    if forbidden:
        raise ValueError("raw package contains forbidden paths: " + ", ".join(forbidden))


def parse_expected_file_prefix(value: str) -> tuple[str, int, str]:
    path_text, separator, expectation = value.partition("=")
    byte_text, hash_separator, expected_sha256 = expectation.partition(":")
    if not separator or not hash_separator:
        raise argparse.ArgumentTypeError(
            "expected file prefix must use /path=bytes:sha256"
        )
    try:
        path = canonical_package_path(path_text)
        byte_count = int(byte_text, 10)
    except (ValueError, TypeError) as error:
        raise argparse.ArgumentTypeError(str(error)) from error
    expected_sha256 = expected_sha256.lower()
    if byte_count <= 0:
        raise argparse.ArgumentTypeError("expected prefix byte count must be positive")
    if len(expected_sha256) != 64 or any(
        character not in "0123456789abcdef" for character in expected_sha256
    ):
        raise argparse.ArgumentTypeError("expected prefix SHA-256 must be 64 hex digits")
    return path, byte_count, expected_sha256


def inspect_raw_package(
    package: Path,
    host_pkg: ModuleType,
    *,
    expected_content_id: str,
    expected_items: int,
    expected_files: int,
    expected_directories: int,
    expected_paths: list[str],
    forbidden_paths: list[str],
    expected_file_prefixes: list[tuple[str, int, str]],
) -> tuple[dict[str, object], list[tuple[str, int, str]]]:
    package = package.resolve(strict=True)
    actual_bytes = package.stat().st_size
    header = host_pkg.Header()
    with package.open("rb") as stream:
        header_bytes = stream.read(len(header))
        if len(header_bytes) != len(header):
            raise ValueError("raw package header is truncated")
        header.unpack(header_bytes)
        if header.magic != 0x7F504B47 or header.type != 1:
            raise ValueError("package is not a raw type-1 PS3 PKG")
        if header.packageSize != actual_bytes:
            raise ValueError("raw package size does not match its header")
        content_id = host_pkg.bytesToStr(host_pkg.nullterm(header.contentID))
        if content_id != expected_content_id:
            raise ValueError(
                f"raw package content ID mismatch: {content_id!r}"
            )
        if header.itemCount != expected_items:
            raise ValueError(
                f"raw package item count mismatch: {header.itemCount}"
            )

        descriptor_size = len(host_pkg.FileHeader())
        descriptor_bytes = descriptor_size * header.itemCount
        if descriptor_bytes <= 0 or descriptor_bytes > header.dataSize:
            raise ValueError("raw package descriptor table is invalid")
        stream.seek(header.dataOff)
        encrypted_descriptors = stream.read(descriptor_bytes)
        if len(encrypted_descriptors) != descriptor_bytes:
            raise ValueError("raw package descriptor table is truncated")
        context = host_pkg.keyToContext(header.QADigest)
        plain_descriptors = host_pkg.crypt(
            context, encrypted_descriptors, descriptor_bytes
        )

        descriptors = []
        for index in range(header.itemCount):
            descriptor = host_pkg.FileHeader()
            start = index * descriptor_size
            descriptor.unpack(plain_descriptors[start : start + descriptor_size])
            descriptors.append(descriptor)
        names_end = max(
            descriptor.fileNameOff + descriptor.fileNameLength
            for descriptor in descriptors
        )
        first_payload = min(descriptor.fileOff for descriptor in descriptors)
        if names_end > first_payload or first_payload > header.dataSize:
            raise ValueError("raw package name table overlaps its payload")
        stream.seek(header.dataOff)
        encrypted_prefix = stream.read(first_payload)
        if len(encrypted_prefix) != first_payload:
            raise ValueError("raw package name table is truncated")
        context = host_pkg.keyToContext(header.QADigest)
        plain_prefix = host_pkg.crypt(context, encrypted_prefix, first_payload)
        plain_data = None
        if expected_file_prefixes:
            stream.seek(header.dataOff)
            encrypted_data = stream.read(header.dataSize)
            if len(encrypted_data) != header.dataSize:
                raise ValueError("raw package data is truncated")
            context = host_pkg.keyToContext(header.QADigest)
            plain_data = host_pkg.crypt(
                context, encrypted_data, header.dataSize
            )

    inventory: list[tuple[str, int, str]] = []
    paths: set[str] = set()
    descriptors_by_path: dict[str, object] = {}
    files = 0
    directories = 0
    for descriptor in descriptors:
        raw_name = plain_prefix[
            descriptor.fileNameOff : descriptor.fileNameOff
            + descriptor.fileNameLength
        ]
        try:
            path = raw_name.split(b"\0", 1)[0].decode("utf-8", "strict")
        except UnicodeDecodeError as error:
            raise ValueError("raw package contains a non-UTF-8 path") from error
        path = canonical_package_path(path)
        if path in paths:
            raise ValueError(f"raw package contains a duplicate path: {path}")
        paths.add(path)
        descriptors_by_path[path] = descriptor
        kind = descriptor.flags & 0xFF
        if kind == host_pkg.TYPE_DIRECTORY:
            entry_type = "directory"
            directories += 1
        elif kind in {host_pkg.TYPE_RAW, host_pkg.TYPE_NPDRMSELF}:
            entry_type = "file"
            files += 1
        else:
            raise ValueError(f"raw package contains unknown entry type: {kind}")
        inventory.append((entry_type, descriptor.fileSize, path))

    if files != expected_files or directories != expected_directories:
        raise ValueError(
            "raw package file/directory counts mismatch: "
            f"files={files} directories={directories}"
        )
    verify_expectations(paths, expected_paths, forbidden_paths)
    verified_prefixes: dict[str, dict[str, object]] = {}
    for path, byte_count, expected_sha256 in expected_file_prefixes:
        descriptor = descriptors_by_path.get(path)
        if descriptor is None:
            raise ValueError(
                f"raw package is missing expected prefix path: {path}"
            )
        kind = descriptor.flags & 0xFF
        if kind not in {host_pkg.TYPE_RAW, host_pkg.TYPE_NPDRMSELF}:
            raise ValueError(f"expected prefix path is not a file: {path}")
        if byte_count > descriptor.fileSize:
            raise ValueError(
                f"expected prefix exceeds packaged file size: {path}"
            )
        if plain_data is None:
            raise ValueError("raw package payload was not decrypted")
        start = descriptor.fileOff
        end = start + byte_count
        if start < 0 or end > len(plain_data):
            raise ValueError(f"packaged file payload is out of bounds: {path}")
        actual_sha256 = hashlib.sha256(plain_data[start:end]).hexdigest()
        if actual_sha256 != expected_sha256:
            raise ValueError(
                f"packaged file prefix mismatch: {path} "
                f"expected={expected_sha256} actual={actual_sha256}"
            )
        verified_prefixes[path] = {
            "bytes": byte_count,
            "sha256": actual_sha256,
        }
    result: dict[str, object] = {
        "schema_version": 1,
        "verified": True,
        "content_id": content_id,
        "items": header.itemCount,
        "files": files,
        "directories": directories,
        "package_bytes": actual_bytes,
        "data_bytes": header.dataSize,
        "qa_digest_hex": bytes(header.QADigest).hex(),
        "raw_package_sha256": sha256_file(package),
        "expected_paths_present": sorted(expected_paths),
        "forbidden_paths_absent": sorted(forbidden_paths),
        "expected_file_prefixes": verified_prefixes,
    }
    return result, inventory


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-tools", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--expected-content-id", required=True)
    parser.add_argument("--expected-items", type=int, required=True)
    parser.add_argument("--expected-files", type=int, required=True)
    parser.add_argument("--expected-directories", type=int, required=True)
    parser.add_argument("--expected-path", action="append", default=[])
    parser.add_argument("--forbid-path", action="append", default=[])
    parser.add_argument(
        "--expected-file-prefix-sha256",
        action="append",
        default=[],
        type=parse_expected_file_prefix,
        metavar="/PATH=BYTES:SHA256",
        help="verify a decrypted packaged file prefix (repeatable)",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--contents-output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result, inventory = inspect_raw_package(
            args.package,
            load_host_pkg(args.host_tools),
            expected_content_id=args.expected_content_id,
            expected_items=args.expected_items,
            expected_files=args.expected_files,
            expected_directories=args.expected_directories,
            expected_paths=args.expected_path,
            forbidden_paths=args.forbid_path,
            expected_file_prefixes=args.expected_file_prefix_sha256,
        )
    except (OSError, ValueError) as error:
        print(f"verify-ps3-raw-pkg: {error}", file=sys.stderr)
        return 2
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    args.contents_output.write_text(
        "".join(f"{kind}\t{size}\t{path}\n" for kind, size, path in inventory),
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
