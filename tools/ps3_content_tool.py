#!/usr/bin/env python3
"""Audit, lock, stage, and verify user-owned OpenMW PS3 content layers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
import uuid
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any


GOTY_REQUIRED_FILES = (
    "Morrowind.esm",
    "Morrowind.bsa",
    "Tribunal.esm",
    "Tribunal.bsa",
    "Bloodmoon.esm",
    "Bloodmoon.bsa",
)
PLUGIN_SUFFIXES = {".esm", ".esp", ".omwaddon", ".omwgame"}
BLOCKED_SOURCE_SUFFIXES = {
    ".bat",
    ".cmd",
    ".com",
    ".dll",
    ".exe",
    ".jar",
    ".lnk",
    ".msi",
    ".ps1",
    ".rar",
    ".url",
    ".zip",
    ".7z",
}
COMPONENT_ID = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class ContentToolError(RuntimeError):
    """A deterministic content-profile validation failure."""


@dataclass(frozen=True)
class FileRecord:
    component_id: str
    relative_path: str
    source_path: Path
    bytes: int
    sha256: str


@dataclass(frozen=True)
class ComponentScan:
    component: dict[str, Any]
    content_root: Path
    records: tuple[FileRecord, ...]
    tree_sha256: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ContentToolError(f"cannot read JSON {path}: {error}") from error


def _expect_type(value: Any, expected: type, field: str) -> None:
    if not isinstance(value, expected):
        raise ContentToolError(f"{field} must be {expected.__name__}")


def _is_plain_content_name(value: Any) -> bool:
    return (
        isinstance(value, str)
        and value not in {"", ".", ".."}
        and PurePosixPath(value).name == value
        and not any(char in value for char in ("/", "\\", ":", "\0", "\r", "\n"))
    )


def validate_profile(profile: Any) -> dict[str, Any]:
    _expect_type(profile, dict, "profile")
    if profile.get("schema_version") != 1:
        raise ContentToolError("profile schema_version must be 1")
    _expect_type(profile.get("profile_id"), str, "profile_id")
    if profile.get("layout_version") != 1:
        raise ContentToolError("layout_version must be 1")

    fallback_archives = profile.get("fallback_archives")
    _expect_type(fallback_archives, list, "fallback_archives")
    if not fallback_archives or not all(
        _is_plain_content_name(item) for item in fallback_archives
    ):
        raise ContentToolError("fallback_archives must contain plain file names")
    if len({item.casefold() for item in fallback_archives}) != len(fallback_archives):
        raise ContentToolError("fallback_archives contains duplicate names")

    components = profile.get("components")
    _expect_type(components, list, "components")
    if not components:
        raise ContentToolError("profile must define at least one component")

    seen_ids: set[str] = set()
    seen_layers: set[int] = set()
    goty_count = 0
    declared_content: set[str] = set()
    for index, component in enumerate(components):
        field = f"components[{index}]"
        _expect_type(component, dict, field)
        component_id = component.get("id")
        if not isinstance(component_id, str) or not COMPONENT_ID.fullmatch(component_id):
            raise ContentToolError(f"{field}.id is invalid")
        if component_id in seen_ids:
            raise ContentToolError(f"duplicate component id: {component_id}")
        seen_ids.add(component_id)

        _expect_type(component.get("display_name"), str, f"{field}.display_name")
        kind = component.get("kind")
        if kind not in {"goty", "mod"}:
            raise ContentToolError(f"{field}.kind must be goty or mod")
        if kind == "goty":
            goty_count += 1
        if type(component.get("required")) is not bool:
            raise ContentToolError(f"{field}.required must be bool")
        layer = component.get("layer")
        if type(layer) is not int or layer < 0:
            raise ContentToolError(f"{field}.layer must be a non-negative integer")
        if layer in seen_layers:
            raise ContentToolError(f"duplicate component layer: {layer}")
        seen_layers.add(layer)
        if component.get("distribution") != "user_supplied_only":
            raise ContentToolError(
                f"{field}.distribution must remain user_supplied_only"
            )

        mode = component.get("content_mode")
        content = component.get("content")
        if mode == "explicit":
            if not isinstance(content, list) or not content:
                raise ContentToolError(f"{field}.content must be a non-empty list")
            for entry in content:
                if not _is_plain_content_name(entry):
                    raise ContentToolError(
                        f"{field}.content entries must be plain file names"
                    )
                folded_entry = entry.casefold()
                if folded_entry in declared_content:
                    raise ContentToolError(f"duplicate declared content: {entry}")
                declared_content.add(folded_entry)
        elif mode == "asset_only":
            if content != []:
                raise ContentToolError(f"{field}.asset_only content must be empty")
        elif mode == "review_required":
            if content is not None:
                raise ContentToolError(f"{field}.review_required content must be null")
        else:
            raise ContentToolError(
                f"{field}.content_mode must be explicit, asset_only, or review_required"
            )

    if goty_count != 1:
        raise ContentToolError("profile must define exactly one GOTY component")
    return profile


def load_profile(path: Path) -> tuple[dict[str, Any], str]:
    profile_bytes = path.read_bytes()
    try:
        profile = json.loads(profile_bytes.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ContentToolError(f"cannot parse profile {path}: {error}") from error
    return validate_profile(profile), sha256_bytes(profile_bytes)


def parse_source_bindings(
    values: list[str], known_components: set[str]
) -> dict[str, Path]:
    result: dict[str, Path] = {}
    for value in values:
        if "=" not in value:
            raise ContentToolError(f"source binding must be COMPONENT=PATH: {value}")
        component_id, raw_path = value.split("=", 1)
        if component_id not in known_components:
            raise ContentToolError(f"unknown source component: {component_id}")
        if component_id in result:
            raise ContentToolError(f"duplicate source binding: {component_id}")
        if not raw_path:
            raise ContentToolError(f"empty source path for {component_id}")
        result[component_id] = Path(raw_path)
    return result


def resolve_content_root(component: dict[str, Any], source: Path) -> Path:
    try:
        root = source.resolve(strict=True)
    except OSError as error:
        raise ContentToolError(
            f"source for {component['id']} cannot be resolved: {error}"
        ) from error
    if not root.is_dir():
        raise ContentToolError(f"source for {component['id']} is not a directory")
    nested = root / "Data Files"
    if nested.is_dir():
        root = nested.resolve(strict=True)
    return root


def normalize_relative(path: Path, root: Path) -> str:
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise ContentToolError("source traversal escaped its content root") from error
    parts: list[str] = []
    for raw_part in relative.parts:
        part = unicodedata.normalize("NFC", raw_part)
        if part in {"", ".", ".."} or any(
            char in part for char in ("/", "\\", ":", "\0")
        ):
            raise ContentToolError(f"unsafe content path component: {raw_part!r}")
        parts.append(part)
    normalized = PurePosixPath(*parts).as_posix()
    if normalized in {"", "."}:
        raise ContentToolError("empty content path")
    return normalized


def component_tree_sha256(records: tuple[FileRecord, ...]) -> str:
    digest = hashlib.sha256()
    for record in records:
        digest.update(record.relative_path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(record.bytes).encode("ascii"))
        digest.update(b"\0")
        digest.update(record.sha256.encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def scan_component(component: dict[str, Any], source: Path) -> ComponentScan:
    root = resolve_content_root(component, source)
    records: list[FileRecord] = []
    folded_paths: dict[str, str] = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ContentToolError(
                f"{component['id']} contains a symbolic link: {path.name}"
            )
        if path.is_dir():
            continue
        if not path.is_file():
            raise ContentToolError(
                f"{component['id']} contains a non-regular file: {path.name}"
            )
        relative_path = normalize_relative(path, root)
        suffix = PurePosixPath(relative_path).suffix.casefold()
        if suffix in BLOCKED_SOURCE_SUFFIXES:
            raise ContentToolError(
                f"{component['id']} contains blocked source type {suffix}: "
                f"{relative_path}"
            )
        folded = relative_path.casefold()
        previous = folded_paths.get(folded)
        if previous is not None:
            raise ContentToolError(
                f"{component['id']} has a case/Unicode-colliding path: "
                f"{previous} and {relative_path}"
            )
        folded_paths[folded] = relative_path
        records.append(
            FileRecord(
                component_id=component["id"],
                relative_path=relative_path,
                source_path=path,
                bytes=path.stat().st_size,
                sha256=sha256_file(path),
            )
        )

    records.sort(key=lambda item: (item.relative_path.casefold(), item.relative_path))
    frozen_records = tuple(records)
    if component["kind"] == "goty":
        available = {record.relative_path.casefold() for record in frozen_records}
        missing = [
            name for name in GOTY_REQUIRED_FILES if name.casefold() not in available
        ]
        if missing:
            raise ContentToolError(
                "GOTY source is missing required files: " + ", ".join(missing)
            )
    return ComponentScan(
        component=component,
        content_root=root,
        records=frozen_records,
        tree_sha256=component_tree_sha256(frozen_records),
    )


def public_component_record(
    component: dict[str, Any], scan: ComponentScan | None
) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": component["id"],
        "display_name": component["display_name"],
        "kind": component["kind"],
        "required": component["required"],
        "layer": component["layer"],
        "distribution": component["distribution"],
        "content_mode": component["content_mode"],
        "content": component["content"],
        "present": scan is not None,
    }
    if scan is None:
        return base

    extensions = Counter(
        PurePosixPath(record.relative_path).suffix.casefold() or "<none>"
        for record in scan.records
    )
    plugins = [
        record.relative_path
        for record in scan.records
        if PurePosixPath(record.relative_path).suffix.casefold() in PLUGIN_SUFFIXES
    ]
    base.update(
        {
            "files": len(scan.records),
            "bytes": sum(record.bytes for record in scan.records),
            "tree_sha256": scan.tree_sha256,
            "extensions": dict(sorted(extensions.items())),
            "plugins": plugins,
        }
    )
    if component["kind"] == "goty":
        by_name = {record.relative_path.casefold(): record for record in scan.records}
        base["required_goty_files"] = [
            {
                "path": name,
                "bytes": by_name[name.casefold()].bytes,
                "sha256": by_name[name.casefold()].sha256,
            }
            for name in GOTY_REQUIRED_FILES
        ]
    return base


def _validate_declared_content(component: dict[str, Any], scan: ComponentScan) -> None:
    if component["content_mode"] != "explicit":
        return
    available = {record.relative_path.casefold() for record in scan.records}
    missing = [
        entry for entry in component["content"] if entry.casefold() not in available
    ]
    if missing:
        raise ContentToolError(
            f"{component['id']} is missing declared content: {', '.join(missing)}"
        )


def build_audit(
    profile_path: Path, source_values: list[str]
) -> tuple[dict[str, Any], dict[str, ComponentScan], dict[str, Any]]:
    profile, profile_sha256 = load_profile(profile_path)
    components = sorted(profile["components"], key=lambda item: item["layer"])
    sources = parse_source_bindings(
        source_values, {component["id"] for component in components}
    )
    scans: dict[str, ComponentScan] = {}
    component_records: list[dict[str, Any]] = []
    missing_required: list[str] = []
    unresolved_content_order: list[str] = []
    for component in components:
        source = sources.get(component["id"])
        scan = None if source is None else scan_component(component, source)
        if scan is not None:
            _validate_declared_content(component, scan)
            scans[component["id"]] = scan
        elif component["required"]:
            missing_required.append(component["id"])
        if component["required"] and component["content_mode"] == "review_required":
            unresolved_content_order.append(component["id"])
        component_records.append(public_component_record(component, scan))

    release_ready = not missing_required and not unresolved_content_order
    report = {
        "schema_version": 1,
        "tool": "ps3-content-tool",
        "profile_id": profile["profile_id"],
        "profile_sha256": profile_sha256,
        "layout_version": profile["layout_version"],
        "source_paths_included": False,
        "components": component_records,
        "fallback_archives": profile["fallback_archives"],
        "content_order": [
            entry
            for component in components
            if component["content_mode"] == "explicit"
            for entry in component["content"]
        ],
        "missing_required_components": missing_required,
        "unresolved_content_order_components": unresolved_content_order,
        "release_ready": release_ready,
    }
    return report, scans, profile


def _lock_components(lock: dict[str, Any]) -> dict[str, dict[str, Any]]:
    components = lock.get("components")
    if not isinstance(components, list):
        raise ContentToolError("lock components are invalid")
    result: dict[str, dict[str, Any]] = {}
    for component in components:
        if not isinstance(component, dict) or not isinstance(component.get("id"), str):
            raise ContentToolError("lock component entry is invalid")
        if component["id"] in result:
            raise ContentToolError(f"duplicate lock component: {component['id']}")
        result[component["id"]] = component
    return result


def _assert_lock_matches(lock: dict[str, Any], report: dict[str, Any]) -> None:
    if lock.get("schema_version") != 1 or lock.get("tool") != "ps3-content-tool":
        raise ContentToolError("lock is not a ps3-content-tool schema-1 audit")
    if not lock.get("release_ready"):
        raise ContentToolError("lock is incomplete and cannot produce a release stage")
    if lock.get("profile_sha256") != report["profile_sha256"]:
        raise ContentToolError("profile changed after the content lock was created")
    locked = _lock_components(lock)
    current = _lock_components(report)
    if set(locked) != set(current):
        raise ContentToolError("component set changed after lock")
    for component_id, current_component in current.items():
        locked_component = locked[component_id]
        for field in ("present", "files", "bytes", "tree_sha256"):
            if locked_component.get(field) != current_component.get(field):
                raise ContentToolError(
                    f"component {component_id} changed after lock ({field})"
                )


def _merged_records(
    profile: dict[str, Any], scans: dict[str, ComponentScan]
) -> tuple[list[FileRecord], list[dict[str, str]]]:
    merged: dict[str, FileRecord] = {}
    overrides: list[dict[str, str]] = []
    for component in sorted(profile["components"], key=lambda item: item["layer"]):
        scan = scans.get(component["id"])
        if scan is None:
            continue
        for record in scan.records:
            folded = record.relative_path.casefold()
            previous = merged.get(folded)
            if previous is not None:
                overrides.append(
                    {
                        "path": record.relative_path,
                        "from_component": previous.component_id,
                        "to_component": record.component_id,
                    }
                )
            merged[folded] = record
    records = sorted(
        merged.values(), key=lambda item: (item.relative_path.casefold(), item.relative_path)
    )
    return records, overrides


def _find_record(records: list[FileRecord], name: str) -> FileRecord:
    matches = [record for record in records if record.relative_path.casefold() == name.casefold()]
    if len(matches) != 1:
        raise ContentToolError(f"staged content is missing required file: {name}")
    return matches[0]


def validate_config_data_path(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ContentToolError("config data path must be a non-empty string")
    if any(char in value for char in ('"', "\\", "\0", "\r", "\n")):
        raise ContentToolError("config data path contains an unsafe character")
    path = PurePosixPath(value)
    if any(part in {"", ".", ".."} for part in path.parts):
        raise ContentToolError("config data path contains an unsafe component")
    return value


def stage_content(
    profile_path: Path,
    lock_path: Path,
    source_values: list[str],
    output: Path,
    data_path: str = "content",
) -> dict[str, Any]:
    data_path = validate_config_data_path(data_path)
    lock = load_json(lock_path)
    if not isinstance(lock, dict):
        raise ContentToolError("content lock must be a JSON object")
    if lock.get("schema_version") != 1 or lock.get("tool") != "ps3-content-tool":
        raise ContentToolError("lock is not a ps3-content-tool schema-1 audit")
    if not lock.get("release_ready"):
        raise ContentToolError("lock is incomplete and cannot produce a release stage")
    report, scans, profile = build_audit(profile_path, source_values)
    _assert_lock_matches(lock, report)
    records, overrides = _merged_records(profile, scans)
    for archive in profile["fallback_archives"]:
        _find_record(records, archive)
    for content in report["content_order"]:
        _find_record(records, content)

    output = output.resolve(strict=False)
    for scan in scans.values():
        source_root = scan.content_root.resolve(strict=True)
        if output == source_root or source_root in output.parents:
            raise ContentToolError("stage output cannot be inside a content source")
    if output.exists():
        raise ContentToolError(f"stage output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.parent / f".{output.name}.tmp-{uuid.uuid4().hex}"
    if temporary.exists():
        raise ContentToolError("unexpected staging temporary path collision")

    try:
        content_root = temporary / "content"
        content_root.mkdir(parents=True)
        manifest_files: list[dict[str, Any]] = []
        for record in records:
            destination = content_root.joinpath(*PurePosixPath(record.relative_path).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(record.source_path, destination)
            copied_sha256 = sha256_file(destination)
            if destination.stat().st_size != record.bytes or copied_sha256 != record.sha256:
                raise ContentToolError(
                    f"copy verification failed for {record.relative_path}"
                )
            manifest_files.append(
                {
                    "path": record.relative_path,
                    "bytes": record.bytes,
                    "sha256": record.sha256,
                    "component": record.component_id,
                }
            )

        config_lines = [f'data="{data_path}"']
        config_lines.extend(
            f"fallback-archive={archive}" for archive in profile["fallback_archives"]
        )
        config_lines.extend(f"content={entry}" for entry in report["content_order"])
        config_text = "\n".join(config_lines) + "\n"
        config_path = temporary / "openmw.cfg"
        config_path.write_text(config_text, encoding="utf-8", newline="\n")

        manifest = {
            "schema_version": 1,
            "tool": "ps3-content-tool",
            "profile_id": profile["profile_id"],
            "profile_sha256": report["profile_sha256"],
            "layout_version": profile["layout_version"],
            "release_ready": True,
            "lock_sha256": sha256_file(lock_path),
            "content_order": report["content_order"],
            "fallback_archives": profile["fallback_archives"],
            "data_path": data_path,
            "files": manifest_files,
            "overrides": overrides,
            "openmw_cfg": {
                "path": "openmw.cfg",
                "bytes": len(config_text.encode("utf-8")),
                "sha256": sha256_bytes(config_text.encode("utf-8")),
            },
        }
        write_json(temporary / "ps3-content-manifest.json", manifest)
        os.replace(temporary, output)
    except BaseException:
        if temporary.exists():
            shutil.rmtree(temporary)
        raise
    return manifest


def _safe_manifest_path(relative_path: str) -> tuple[str, ...]:
    if not isinstance(relative_path, str):
        raise ContentToolError("manifest path must be a string")
    path = PurePosixPath(relative_path)
    if (
        path.is_absolute()
        or not path.parts
        or any(
            part in {"", ".", ".."}
            or any(char in part for char in ("\\", ":", "\0"))
            for part in path.parts
        )
    ):
        raise ContentToolError(f"unsafe manifest path: {relative_path!r}")
    return path.parts


def verify_stage(stage: Path) -> dict[str, Any]:
    try:
        stage = stage.resolve(strict=True)
    except OSError as error:
        raise ContentToolError(f"cannot resolve stage: {error}") from error
    manifest = load_json(stage / "ps3-content-manifest.json")
    if manifest.get("schema_version") != 1 or manifest.get("tool") != "ps3-content-tool":
        raise ContentToolError("invalid staged content manifest")
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ContentToolError("manifest files list is invalid")

    content_root = stage / "content"
    if content_root.is_symlink() or not content_root.is_dir():
        raise ContentToolError("staged content root is missing or symbolic")
    for path in content_root.rglob("*"):
        if path.is_symlink():
            raise ContentToolError(
                f"staged content contains a symbolic link: {path.name}"
            )

    expected_paths: set[str] = set()
    verified_bytes = 0
    for entry in files:
        if not isinstance(entry, dict):
            raise ContentToolError("manifest file entry is invalid")
        relative_path = entry.get("path")
        parts = _safe_manifest_path(relative_path)
        if relative_path.casefold() in expected_paths:
            raise ContentToolError(f"duplicate manifest path: {relative_path}")
        expected_paths.add(relative_path.casefold())
        path = content_root.joinpath(*parts)
        if not path.is_file():
            raise ContentToolError(f"staged file is missing: {relative_path}")
        if path.stat().st_size != entry.get("bytes"):
            raise ContentToolError(f"staged file size changed: {relative_path}")
        if sha256_file(path) != entry.get("sha256"):
            raise ContentToolError(f"staged file hash changed: {relative_path}")
        verified_bytes += path.stat().st_size

    actual_paths = {
        normalize_relative(path, content_root).casefold()
        for path in content_root.rglob("*")
        if path.is_file()
    }
    if actual_paths != expected_paths:
        raise ContentToolError("staged content contains an unmanifested or missing file")

    config = manifest.get("openmw_cfg")
    if not isinstance(config, dict):
        raise ContentToolError("manifest openmw_cfg entry is invalid")
    config_path = stage.joinpath(*_safe_manifest_path(config.get("path")))
    if not config_path.is_file():
        raise ContentToolError("staged openmw.cfg is missing")
    if config_path.stat().st_size != config.get("bytes"):
        raise ContentToolError("staged openmw.cfg size changed")
    if sha256_file(config_path) != config.get("sha256"):
        raise ContentToolError("staged openmw.cfg hash changed")

    return {
        "schema_version": 1,
        "profile_id": manifest.get("profile_id"),
        "verified": True,
        "files": len(files),
        "bytes": verified_bytes,
        "manifest_sha256": sha256_file(stage / "ps3-content-manifest.json"),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser("audit", help="create a source lock/audit")
    audit_parser.add_argument("--profile", type=Path, required=True)
    audit_parser.add_argument("--source", action="append", default=[])
    audit_parser.add_argument("--output", type=Path)
    audit_parser.add_argument("--allow-incomplete", action="store_true")

    stage_parser = subparsers.add_parser("stage", help="stage an exact complete lock")
    stage_parser.add_argument("--profile", type=Path, required=True)
    stage_parser.add_argument("--lock", type=Path, required=True)
    stage_parser.add_argument("--source", action="append", default=[])
    stage_parser.add_argument("--output", type=Path, required=True)
    stage_parser.add_argument(
        "--data-path",
        default="content",
        help="data= path written to the staged openmw.cfg",
    )

    verify_parser = subparsers.add_parser("verify", help="verify a staged content tree")
    verify_parser.add_argument("--stage", type=Path, required=True)
    verify_parser.add_argument("--output", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "audit":
            report, _, _ = build_audit(args.profile, args.source)
            if args.output:
                write_json(args.output, report)
            else:
                print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
            if not report["release_ready"] and not args.allow_incomplete:
                print(
                    "content audit is incomplete; pass --allow-incomplete only for diagnostics",
                    file=sys.stderr,
                )
                return 3
            return 0
        if args.command == "stage":
            manifest = stage_content(
                args.profile,
                args.lock,
                args.source,
                args.output,
                data_path=args.data_path,
            )
            print(
                json.dumps(
                    {
                        "schema_version": 1,
                        "profile_id": manifest["profile_id"],
                        "release_ready": True,
                        "files": len(manifest["files"]),
                        "bytes": sum(entry["bytes"] for entry in manifest["files"]),
                        "overrides": len(manifest["overrides"]),
                        "manifest_sha256": sha256_file(
                            args.output / "ps3-content-manifest.json"
                        ),
                    },
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "verify":
            verification = verify_stage(args.stage)
            if args.output:
                write_json(args.output, verification)
            else:
                print(json.dumps(verification, ensure_ascii=False, indent=2, sort_keys=True))
            return 0
    except (ContentToolError, OSError) as error:
        print(f"ps3-content-tool: {error}", file=sys.stderr)
        return 2
    raise AssertionError("unreachable command")


if __name__ == "__main__":
    raise SystemExit(main())
