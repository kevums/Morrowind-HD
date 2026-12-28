#!/usr/bin/env python3
"""Generate the source-grounded WP-030 dependency inventory and graph."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SOURCE_SUFFIXES = {".c", ".cc", ".cpp", ".h", ".hh", ".hpp", ".hxx", ".inl"}
SOURCE_GROUPS = (
    "apps/openmw",
    "components",
    "extern/Base64",
    "extern/oics",
    "extern/osg-ffmpeg-videoplayer",
    "extern/smhasher",
    "extern/sol3",
    "extern/sol_config",
)

REQUIRED_CACHE_VALUES = {
    "BUILD_OPENMW": "ON",
    "BUILD_LAUNCHER": "OFF",
    "BUILD_WIZARD": "OFF",
    "BUILD_MWINIIMPORTER": "OFF",
    "BUILD_OPENCS": "OFF",
    "BUILD_ESSIMPORTER": "OFF",
    "BUILD_BSATOOL": "OFF",
    "BUILD_ESMTOOL": "OFF",
    "BUILD_NIFTEST": "OFF",
    "BUILD_DOCS": "OFF",
    "BUILD_COMPONENTS_TESTS": "OFF",
    "BUILD_BENCHMARKS": "OFF",
    "BUILD_NAVMESHTOOL": "OFF",
    "BUILD_BULLETOBJECTTOOL": "OFF",
    "BUILD_OPENCS_TESTS": "OFF",
    "BUILD_OPENMW_TESTS": "OFF",
    "BUILD_WITH_CODE_COVERAGE": "OFF",
    "USE_LUAJIT": "OFF",
    "DEPLOY_QT_TRANSLATIONS": "OFF",
    "OPENMW_USE_SYSTEM_BULLET": "ON",
    "OPENMW_USE_SYSTEM_OSG": "ON",
    "OPENMW_USE_SYSTEM_MYGUI": "ON",
    "OPENMW_USE_SYSTEM_RECASTNAVIGATION": "ON",
    "OPENMW_USE_SYSTEM_SQLITE3": "ON",
    "OPENMW_USE_SYSTEM_YAML_CPP": "ON",
    "OPENMW_USE_SYSTEM_ICU": "ON",
    "BUILD_SHARED_LIBS": "OFF",
    "BULLET_STATIC": "ON",
    "OSG_STATIC": "ON",
    "MYGUI_STATIC": "ON",
    "RECASTNAVIGATION_STATIC": "ON",
    "YAML_CPP_STATIC": "ON",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(source: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(source), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def parse_cache(path: Path) -> dict[str, str]:
    expression = re.compile(r"^\s*set\(\s*([A-Za-z0-9_]+)\s+(ON|OFF)\s+CACHE\s+BOOL\b", re.MULTILINE)
    return {match.group(1): match.group(2) for match in expression.finditer(path.read_text(encoding="utf-8"))}


def validate_evidence(source: Path, references: list[str]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for reference in references:
        relative, line_text = reference.rsplit(":", 1)
        line = int(line_text)
        path = source / relative
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        if line < 1 or line > len(lines):
            raise RuntimeError(f"Evidence line is outside file: {reference}")
        result.append({"reference": reference, "text": lines[line - 1].strip()})
    return result


def source_footprint(source: Path, relative: str) -> dict[str, Any]:
    root = source / relative
    files = sorted(
        (path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in SOURCE_SUFFIXES),
        key=lambda path: path.as_posix(),
    )
    lines = 0
    bytes_total = 0
    for path in files:
        data = path.read_bytes()
        bytes_total += len(data)
        lines += len(data.splitlines())
    return {"path": relative, "files": len(files), "lines": lines, "bytes": bytes_total}


def measured_candidates(ps3dev: Path | None, candidates: list[str]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for relative in candidates:
        item: dict[str, Any] = {"path": relative}
        if ps3dev is None:
            item["status"] = "not_measured"
        else:
            path = ps3dev / relative
            if path.is_file():
                item.update({"status": "present", "bytes": path.stat().st_size, "sha256": sha256(path)})
            else:
                item["status"] = "missing"
        result.append(item)
    return result


def write_dot(dependencies: list[dict[str, Any]], path: Path) -> None:
    status_color = {
        "renderer_gate": "#ef9a9a",
        "native_backend_required": "#ffcc80",
        "source_port_or_native_adapter_required": "#ffcc80",
        "source_port_required": "#ffe082",
        "source_port_required_high_memory_risk": "#ffab91",
        "ps3_portlib_candidate": "#a5d6a7",
        "mixed_ps3_candidates_and_renderer_gate": "#fff59d",
        "bundled_compile_validation_required": "#90caf9",
        "bundled_low_risk": "#b3e5fc",
    }
    dependency_ids = {item["id"] for item in dependencies}
    core_nodes = {
        required
        for item in dependencies
        for required in item["required_by"]
        if required not in dependency_ids
    }
    lines = [
        "digraph openmw_ps3_runtime_dependencies {",
        '  graph [rankdir="LR", bgcolor="transparent"];',
        '  node [shape="box", style="rounded,filled", fontname="Arial"];',
        '  edge [color="#616161"];',
        '  runtime [label="OpenMW PS3 runtime", fillcolor="#ce93d8"];',
        '  core_openmw_lib [label="openmw-lib", fillcolor="#b39ddb"];',
        '  core_components [label="components", fillcolor="#b39ddb"];',
        "  runtime -> core_openmw_lib;",
        "  core_openmw_lib -> core_components;",
        "  core_components -> core_BSA;",
        "  core_openmw_lib -> core_osg_ffmpeg_videoplayer;",
        "  dep_osg -> core_image_plugins;",
    ]
    for core in sorted(core_nodes - {"openmw-lib", "components"}):
        node = "core_" + re.sub(r"[^A-Za-z0-9_]", "_", core)
        lines.append(f'  {node} [label="{core}", fillcolor="#d1c4e9"];')
    for item in dependencies:
        node = "dep_" + re.sub(r"[^A-Za-z0-9_]", "_", item["id"])
        color = status_color.get(item["port_status"], "#eeeeee")
        label = str(item["name"]).replace('"', "'")
        lines.append(f'  {node} [label="{label}", fillcolor="{color}"];')
        for required in item["required_by"]:
            if required in dependency_ids:
                parent = "dep_" + re.sub(r"[^A-Za-z0-9_]", "_", required)
            else:
                parent = "core_" + re.sub(r"[^A-Za-z0-9_]", "_", required)
            lines.append(f"  {parent} -> {node};")
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_markdown(report: dict[str, Any], path: Path) -> None:
    dependencies = report["dependencies"]
    lines = [
        "# WP-030 OpenMW PS3 Dependency Inventory",
        "",
        f"Upstream commit: `{report['upstream']['commit']}`",
        f"Runtime cache validation: `{report['runtime_cache']['status']}`",
        f"Dependencies classified: {len(dependencies)}",
        "",
        "The size ranges below are planning estimates for linked PPU text and read-only data, not measurements.",
        "Measured `.a` sizes identify what exists in the pinned PS3 toolchain but do not predict final linked size.",
        "",
        "## Port matrix",
        "",
        "| Dependency | Status | Target policy | Rough MiB | Pinned PS3 candidates |",
        "|---|---|---|---:|---|",
    ]
    for item in dependencies:
        size = item["rough_linked_footprint_mib"]
        candidates = item["ps3_candidates"]
        present = [f"`{value['path']}` ({value.get('bytes', '?')} B)" for value in candidates if value["status"] == "present"]
        candidate_text = "<br>".join(present) if present else "none measured"
        policy = str(item["target_policy"]).replace("_", " ")
        lines.append(
            f"| {item['name']} | `{item['port_status']}` | {policy} | {size[0]}–{size[1]} | {candidate_text} |"
        )
    lines.extend(
        [
            "",
            "## Minimal target switches",
            "",
            "The initial-cache preset keeps only the game runtime, standard Lua, static libraries, and curated prebuilt",
            "dependency discovery. It intentionally does not use target-side FetchContent.",
            "",
            "| Cache variable | Value |",
            "|---|---:|",
        ]
    )
    for name, value in sorted(report["runtime_cache"]["values"].items()):
        lines.append(f"| `{name}` | `{value}` |")
    lines.extend(
        [
            "",
            "## Upstream source footprint",
            "",
            "These are source counts at the pinned commit, useful for relative port-surface sizing only.",
            "",
            "| Source group | Files | Lines | Bytes |",
            "|---|---:|---:|---:|",
        ]
    )
    for item in report["source_footprint"]:
        lines.append(f"| `{item['path']}` | {item['files']} | {item['lines']} | {item['bytes']} |")
    lines.extend(["", "## Dependencies eliminated from the target", ""])
    for item in report["eliminated_target_dependencies"]:
        lines.append(f"- **{item['name']}:** {item['reason']}")
    lines.extend(
        [
            "",
            "## Gate result",
            "",
            "The minimal cache is a validated configuration contract, not a claim that OpenMW can configure for PS3 today.",
            "The blocking chain is OSG/OpenGL front-end selection, followed by cross-built ICU, Bullet, MyGUI, Boost,",
            "Recast, SQLite, Lua, LZ4, FFmpeg/audio, and their endian/ABI fixtures. SDL2, yaml-cpp, zlib, image codecs,",
            "and native RSX/audio/video libraries are present only as candidates until compile, ABI, license, and runtime",
            "tests pass. WP-130 remains the go/pivot gate before full engine integration.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--config", type=Path, default=repository / "config" / "dependency-port-plan.json")
    parser.add_argument("--source", type=Path, default=repository / "upstream" / "openmw")
    parser.add_argument("--ps3dev", type=Path)
    parser.add_argument("--output-dir", type=Path, default=repository / "reports" / "dependencies")
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    source = args.source.resolve()
    commit = git(source, "rev-parse", "HEAD")
    if commit != config["upstream_commit"]:
        raise RuntimeError(f"Upstream commit mismatch: expected {config['upstream_commit']}, got {commit}")

    runtime_cache_path = repository / config["runtime_cache"]
    cache_values = parse_cache(runtime_cache_path)
    mismatches = {
        name: {"expected": expected, "actual": cache_values.get(name)}
        for name, expected in REQUIRED_CACHE_VALUES.items()
        if cache_values.get(name) != expected
    }
    if mismatches:
        raise RuntimeError(f"Runtime cache mismatch: {json.dumps(mismatches, sort_keys=True)}")

    dependencies = copy.deepcopy(config["dependencies"])
    for item in dependencies:
        item["evidence_details"] = validate_evidence(source, item["evidence"])
        item["ps3_candidates"] = measured_candidates(args.ps3dev, item["ps3_candidate_libraries"])
        item.pop("ps3_candidate_libraries")

    reports = args.output_dir.resolve()
    reports.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema_version": 1,
        "work_package": "WP-030",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "upstream": {
            "commit": commit,
            "tree_state": "clean" if not git(source, "status", "--porcelain=v1", "--untracked-files=no") else "tracked_changes_present",
        },
        "runtime_cache": {
            "path": config["runtime_cache"],
            "status": "validated_contract_not_yet_configure_ready",
            "values": dict(sorted(cache_values.items())),
        },
        "summary": {
            "dependency_count": len(dependencies),
            "by_port_status": dict(sorted(Counter(item["port_status"] for item in dependencies).items())),
            "measured_ps3_candidate_archives": sum(
                candidate["status"] == "present"
                for item in dependencies
                for candidate in item["ps3_candidates"]
            ),
        },
        "size_estimate_policy": config["size_estimate_policy"],
        "source_footprint": [source_footprint(source, relative) for relative in SOURCE_GROUPS],
        "dependencies": dependencies,
        "eliminated_target_dependencies": config["eliminated_target_dependencies"],
        "next_gates": [
            "WP-090 donor classification promotion",
            "WP-100 and WP-105 native RSX substrate",
            "WP-110/WP-120/WP-125 renderer trace and shader work",
            "WP-130 written renderer go/pivot decision",
            "format-specific endian fixtures before corresponding runtime paths",
        ],
    }

    json_path = reports / "openmw-runtime-dependencies.json"
    markdown_path = reports / "openmw-runtime-dependencies.md"
    dot_path = reports / "openmw-runtime-dependencies.dot"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(report, markdown_path)
    write_dot(dependencies, dot_path)
    print(f"Wrote {json_path}")
    print(f"Wrote {markdown_path}")
    print(f"Wrote {dot_path}")
    print(json.dumps(report["summary"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
