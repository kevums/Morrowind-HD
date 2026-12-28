#!/usr/bin/env python3
"""Verify the installed OpenMW engine plus owner-content overlay contract."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any


EXPECTED_ARCHIVES = ["Morrowind.bsa", "Tribunal.bsa", "Bloodmoon.bsa"]
EXPECTED_CONTENT = ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"]
USER_CONFIG_RUNTIME = "/app_home/config/openmw/openmw.cfg"
GLOBAL_CONFIG_PACKAGE = "/USRDIR/openmw/openmw.cfg"


class LayoutError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_package_path(value: str) -> str:
    if not value.startswith("/"):
        raise LayoutError(f"package path is not absolute: {value!r}")
    path = PurePosixPath(value)
    if any(part in {"", ".", ".."} for part in path.parts[1:]):
        raise LayoutError(f"unsafe package path: {value!r}")
    return value


def runtime_to_package_path(value: str) -> str:
    prefix = "/app_home"
    if value == prefix:
        return "/USRDIR"
    if not value.startswith(prefix + "/"):
        raise LayoutError(f"runtime path is outside /app_home: {value!r}")
    return safe_package_path("/USRDIR" + value[len(prefix) :])


def parse_inventory(path: Path) -> dict[str, tuple[str, int]]:
    inventory: dict[str, tuple[str, int]] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split("\t", 2)
        if len(fields) != 3 or fields[0] not in {"file", "directory"}:
            raise LayoutError(f"invalid package inventory line {number}")
        try:
            size = int(fields[1])
        except ValueError as error:
            raise LayoutError(f"invalid package size on line {number}") from error
        if size < 0 or (fields[0] == "directory" and size != 0):
            raise LayoutError(f"invalid package size on line {number}")
        package_path = safe_package_path(fields[2])
        if package_path in inventory:
            raise LayoutError(f"duplicate package inventory path: {package_path}")
        inventory[package_path] = (fields[0], size)
    if not inventory:
        raise LayoutError("package inventory is empty")
    return inventory


def parse_config(path: Path) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    for number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise LayoutError(f"invalid config line {number}: {path}")
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise LayoutError(f"empty config key on line {number}: {path}")
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        values.setdefault(key, []).append(value)
    return values


def parse_payload_manifest(path: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    pattern = re.compile(r"^([0-9a-f]{64}) [ *](\./.+)$")
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = pattern.fullmatch(line)
        if match is None:
            raise LayoutError(f"invalid payload manifest line {number}")
        package_path = safe_package_path("/" + match.group(2)[2:])
        if package_path in hashes:
            raise LayoutError(f"duplicate payload manifest path: {package_path}")
        hashes[package_path] = match.group(1)
    if not hashes:
        raise LayoutError("payload manifest is empty")
    return hashes


def require_file(inventory: dict[str, tuple[str, int]], path: str) -> int:
    entry = inventory.get(path)
    if entry is None or entry[0] != "file":
        raise LayoutError(f"installed content is missing file: {path}")
    return entry[1]


def require_directory(inventory: dict[str, tuple[str, int]], path: str) -> None:
    entry = inventory.get(path)
    if entry is None or entry[0] != "directory":
        raise LayoutError(f"installed content is missing directory: {path}")


def goty_core_records(lock: dict[str, Any]) -> list[dict[str, Any]]:
    components = lock.get("components")
    if not isinstance(components, list):
        raise LayoutError("content lock has no component list")
    goty = [item for item in components if isinstance(item, dict) and item.get("id") == "goty"]
    if len(goty) != 1:
        raise LayoutError("content lock must contain exactly one GOTY component")
    records = goty[0].get("required_goty_files")
    if not isinstance(records, list) or len(records) != 6:
        raise LayoutError("content lock must pin six GOTY core files")
    return records


def engine_stage_inventory(engine_stage: Path) -> set[str]:
    paths: set[str] = set()
    for item in engine_stage.rglob("*"):
        if item.is_file():
            relative = item.relative_to(engine_stage).as_posix()
            paths.add(safe_package_path("/" + relative))
    return paths


def verify_layout(
    engine_stage: Path,
    package_contents: Path,
    owner_config: Path,
    content_lock: Path,
    payload_manifest: Path,
    expected_data_root: str,
) -> dict[str, Any]:
    engine_stage = engine_stage.resolve(strict=True)
    package_contents = package_contents.resolve(strict=True)
    owner_config = owner_config.resolve(strict=True)
    content_lock = content_lock.resolve(strict=True)
    payload_manifest = payload_manifest.resolve(strict=True)
    if not engine_stage.is_dir():
        raise LayoutError("engine stage is not a directory")

    eboot = engine_stage / "USRDIR" / "EBOOT.BIN"
    global_config = engine_stage / GLOBAL_CONFIG_PACKAGE.removeprefix("/")
    if not eboot.is_file() or eboot.stat().st_size == 0:
        raise LayoutError("engine stage has no EBOOT.BIN")
    if not global_config.is_file():
        raise LayoutError("engine stage has no global openmw.cfg")

    inventory = parse_inventory(package_contents)
    if "/USRDIR/EBOOT.BIN" in inventory:
        raise LayoutError("content overlay would replace EBOOT.BIN")
    payload_hashes = parse_payload_manifest(payload_manifest)
    inventory_files = {
        path for path, (kind, _) in inventory.items() if kind == "file"
    }
    if set(payload_hashes) != inventory_files:
        missing_hashes = sorted(inventory_files.difference(payload_hashes))
        unexpected_hashes = sorted(set(payload_hashes).difference(inventory_files))
        raise LayoutError(
            "payload manifest and package file inventory differ: "
            f"missing_hashes={missing_hashes[:3]} "
            f"unexpected_hashes={unexpected_hashes[:3]}"
        )
    global_values = parse_config(global_config)
    owner_values = parse_config(owner_config)
    if "?userconfig?" not in global_values.get("config", []):
        raise LayoutError("global config does not compose ?userconfig?")
    if "./resources" not in global_values.get("resources", []):
        raise LayoutError("global config does not select free runtime resources")
    if "./resources/vfs-mw" not in global_values.get("data", []):
        raise LayoutError("global config does not select the free VFS layer")
    if owner_values.get("replace") == ["config"]:
        raise LayoutError("owner config must not replace the free global config")
    if owner_values.get("data") != [expected_data_root]:
        raise LayoutError("owner config data path does not match the expected root")
    if owner_values.get("fallback-archive") != EXPECTED_ARCHIVES:
        raise LayoutError("owner config archive order is not the GOTY order")
    if owner_values.get("content") != EXPECTED_CONTENT:
        raise LayoutError("owner config content order is not the GOTY order")

    user_config_package = runtime_to_package_path(USER_CONFIG_RUNTIME)
    user_config_bytes = require_file(inventory, user_config_package)
    if user_config_bytes != owner_config.stat().st_size:
        raise LayoutError("packaged user config size differs from retained config")
    owner_config_sha256 = sha256_file(owner_config)
    if payload_hashes[user_config_package] != owner_config_sha256:
        raise LayoutError("packaged user config hash differs from retained config")
    data_package_root = runtime_to_package_path(expected_data_root)
    require_directory(inventory, data_package_root)

    lock = json.loads(content_lock.read_text(encoding="utf-8"))
    core_records = goty_core_records(lock)
    core: list[dict[str, Any]] = []
    for record in core_records:
        name = record.get("path")
        expected_bytes = record.get("bytes")
        expected_sha256 = record.get("sha256")
        if (
            not isinstance(name, str)
            or not isinstance(expected_bytes, int)
            or not isinstance(expected_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None
        ):
            raise LayoutError("content lock contains an invalid GOTY record")
        package_path = data_package_root + "/" + name
        actual_bytes = require_file(inventory, package_path)
        if actual_bytes != expected_bytes:
            raise LayoutError(f"installed core file size changed: {name}")
        if payload_hashes[package_path] != expected_sha256:
            raise LayoutError(f"installed core file hash changed: {name}")
        core.append(
            {
                "path": package_path,
                "bytes": actual_bytes,
                "sha256": expected_sha256,
            }
        )

    engine_paths = engine_stage_inventory(engine_stage)
    collisions = sorted(engine_paths.intersection(inventory))
    unexpected_collisions = [path for path in collisions if path != "/PARAM.SFO"]
    if unexpected_collisions:
        raise LayoutError(
            "content overlay unexpectedly replaces engine files: "
            + ", ".join(unexpected_collisions)
        )

    return {
        "schema_version": 1,
        "verified": True,
        "engine_eboot": {
            "path": "/USRDIR/EBOOT.BIN",
            "bytes": eboot.stat().st_size,
            "sha256": sha256_file(eboot),
            "preserved_by_content_overlay": True,
        },
        "global_config": {
            "runtime_path": "/app_home/openmw/openmw.cfg",
            "package_path": GLOBAL_CONFIG_PACKAGE,
            "sha256": sha256_file(global_config),
            "composes_user_config": True,
            "free_resources_preserved": True,
        },
        "owner_config": {
            "runtime_path": USER_CONFIG_RUNTIME,
            "package_path": user_config_package,
            "bytes": user_config_bytes,
            "sha256": owner_config_sha256,
        },
        "owned_data": {
            "runtime_path": expected_data_root,
            "package_path": data_package_root,
            "fallback_archives": EXPECTED_ARCHIVES,
            "content_order": EXPECTED_CONTENT,
            "core_files": core,
        },
        "overlay": {
            "inventory_items": len(inventory),
            "engine_path_collisions": collisions,
            "unexpected_engine_path_collisions": unexpected_collisions,
            "eboot_absent": True,
        },
        "inputs": {
            "package_contents_sha256": sha256_file(package_contents),
            "content_lock_sha256": sha256_file(content_lock),
            "payload_manifest_sha256": sha256_file(payload_manifest),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-stage", type=Path, required=True)
    parser.add_argument("--package-contents", type=Path, required=True)
    parser.add_argument("--owner-config", type=Path, required=True)
    parser.add_argument("--content-lock", type=Path, required=True)
    parser.add_argument("--payload-manifest", type=Path, required=True)
    parser.add_argument("--expected-data-root", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify_layout(
            args.engine_stage,
            args.package_contents,
            args.owner_config,
            args.content_lock,
            args.payload_manifest,
            args.expected_data_root,
        )
    except (OSError, json.JSONDecodeError, LayoutError) as error:
        print(f"verify-ps3-installed-content-layout: {error}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
