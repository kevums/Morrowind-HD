#!/usr/bin/env python3
"""Create the WP-010 JSON/Markdown evidence report."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


VALID_LABELS = {
    "compile_only",
    "emulator_tested",
    "real_hardware_tested",
    "not_tested",
}

CAPABILITIES = [
    "cxx20_language_mode",
    "exceptions",
    "rtti_dynamic_cast",
    "static_initialization",
    "static_destruction",
    "threads_mutex_condition_tls",
    "atomics",
    "chrono_and_sleep",
    "filesystem",
    "cxx20_library_types",
    "aligned_allocation",
    "endian",
    "large_file_offsets",
    "floating_point_environment",
    "locale_utf",
    "udp_socket",
    "process_memory_usage",
]


def file_info(path: Path) -> dict[str, object]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": str(path.resolve()), "bytes": path.stat().st_size, "sha256": digest}


def parse_runtime(path: Path | None) -> tuple[dict[str, dict[str, object]], dict[str, object]]:
    if path is None:
        return {}, {"begin_seen": False, "end_seen": False, "reported_failures": None}
    results: dict[str, dict[str, object]] = {}
    begin_seen = False
    end_seen = False
    reported_failures: int | None = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "OPENMW_PS3_PROBE_BEGIN " in line:
            begin_seen = True
        end_marker = "OPENMW_PS3_PROBE_END failures="
        end_position = line.find(end_marker)
        if end_position >= 0:
            end_seen = True
            failure_text = line[end_position + len(end_marker):].strip().split()[0]
            reported_failures = int(failure_text)
        marker = "OPENMW_PS3_PROBE "
        position = line.find(marker)
        if position < 0:
            continue
        record = json.loads(line[position + len(marker):])
        if record.get("status") not in VALID_LABELS:
            raise SystemExit(f"invalid embedded result label: {record}")
        results[str(record["name"])] = record
    return results, {
        "begin_seen": begin_seen,
        "end_seen": end_seen,
        "reported_failures": reported_failures,
    }


def command_output(command: list[str]) -> str:
    return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--elf", type=Path, required=True)
    parser.add_argument("--map", dest="map_file", type=Path, required=True)
    parser.add_argument("--size-report", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--toolchain-lock", type=Path, required=True)
    parser.add_argument("--runtime-log", type=Path)
    parser.add_argument("--runtime-label", choices=sorted(VALID_LABELS))
    parser.add_argument("--emulator-log", type=Path)
    parser.add_argument("--emulator-exe", type=Path)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    args = parser.parse_args()

    if args.runtime_log and not args.runtime_label:
        raise SystemExit("--runtime-label is required with --runtime-log")
    if args.runtime_label in {"emulator_tested", "real_hardware_tested"} and not args.runtime_log:
        raise SystemExit("runtime evidence label requires a captured runtime log")

    runtime, runtime_capture = parse_runtime(args.runtime_log)
    toolchain_lock = json.loads(args.toolchain_lock.read_text(encoding="utf-8"))
    capabilities = []
    for name in CAPABILITIES:
        observed = runtime.get(name)
        if observed is None:
            if args.runtime_log:
                capabilities.append({
                    "name": name,
                    "status": args.runtime_label,
                    "passed": False,
                    "detail": "runtime log contains no result record for this capability",
                    "embedded_status": None,
                })
            else:
                capabilities.append({
                    "name": name,
                    "status": "compile_only",
                    "passed": True,
                    "detail": "included in the successfully linked full probe; runtime not yet attached",
                    "embedded_status": None,
                })
        else:
            capabilities.append({
                "name": name,
                "status": args.runtime_label,
                "passed": bool(observed["passed"]),
                "detail": str(observed.get("detail", "")),
                "embedded_status": observed["status"],
            })

    runtime_capture["complete"] = bool(
        args.runtime_log
        and runtime_capture["begin_seen"]
        and runtime_capture["end_seen"]
        and all(name in runtime for name in CAPABILITIES)
    )

    report = {
        "schema_version": 1,
        "work_package": "WP-010",
        "toolchain": toolchain_lock,
        "compiler_version": command_output([str(args.compiler), "--version"]).splitlines()[0],
        "artifacts": {
            "elf": file_info(args.elf),
            "linker_map": file_info(args.map_file),
            "size_report": file_info(args.size_report),
        },
        "runtime_log": file_info(args.runtime_log) if args.runtime_log else None,
        "emulator": {
            "executable": file_info(args.emulator_exe) if args.emulator_exe else None,
            "log": file_info(args.emulator_log) if args.emulator_log else None,
            "version": (
                args.emulator_log.read_text(encoding="utf-8-sig", errors="replace").splitlines()[0]
                if args.emulator_log else None
            ),
        } if args.emulator_log or args.emulator_exe else None,
        "runtime_capture": runtime_capture,
        "capabilities": capabilities,
        "status_labels": sorted(VALID_LABELS),
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# WP-010 PPU C++20 capability report",
        "",
        f"- Compiler: `{report['compiler_version']}`",
        f"- ELF: `{report['artifacts']['elf']['path']}`",
        f"- ELF SHA-256: `{report['artifacts']['elf']['sha256']}`",
        f"- Runtime evidence: `{args.runtime_label if args.runtime_log else 'not attached'}`",
        *(
            [f"- Emulator: `{report['emulator']['version']}`"]
            if report["emulator"] else []
        ),
        "",
        "| Capability | Status | Result | Detail |",
        "|---|---|---:|---|",
    ]
    for item in capabilities:
        detail = str(item["detail"]).replace("|", "\\|")
        lines.append(
            f"| `{item['name']}` | `{item['status']}` | "
            f"{'PASS' if item['passed'] else 'FAIL'} | {detail} |"
        )
    lines.extend([
        "",
        "Compile-only results prove only that the complete probe compiled and linked. "
        "RPCS3 and physical-console evidence are promoted only from attached logs.",
        "",
    ])
    args.out_md.write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
