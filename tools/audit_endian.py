#!/usr/bin/env python3
"""Generate the WP-020 source-level endian-risk inventory.

The regex findings are review candidates, not automatic defect claims. Manual
classifications identify the first boundaries that must be converted or
verified before the affected OpenMW path is enabled on PS3.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


SOURCE_SUFFIXES = {".c", ".cc", ".cpp", ".h", ".hh", ".hpp", ".hxx", ".inl"}
SCAN_ROOTS = ("apps", "components")


@dataclass(frozen=True)
class Pattern:
    name: str
    description: str
    expression: re.Pattern[str]


PATTERNS = (
    Pattern(
        "packed_layout",
        "compiler-controlled packed layout",
        re.compile(r"#\s*pragma\s+pack|__attribute__\s*\(\(\s*packed", re.IGNORECASE),
    ),
    Pattern(
        "typed_stream_io",
        "stream I/O involving object storage and sizeof without visible endian conversion",
        re.compile(
            r"\b(?:read|write)\s*\([^;]{0,600}(?:reinterpret_cast\s*<|\(\s*(?:const\s+)?char\s*\*\s*\))"
            r"[^;]{0,600}\bsizeof\s*\(",
            re.DOTALL,
        ),
    ),
    Pattern(
        "native_object_memcpy",
        "memcpy involving object storage and sizeof",
        re.compile(r"\b(?:memcpy|memmove)\s*\([^;]{0,600}&\w+[^;]{0,600}\bsizeof\s*\(", re.DOTALL),
    ),
    Pattern(
        "typed_buffer_alias",
        "buffer reinterpreted as a non-byte pointer",
        re.compile(
            r"reinterpret_cast\s*<\s*(?!(?:const\s+)?(?:char|unsigned\s+char|std::byte|Bytef)\s*\*)"
            r"[^>]+\*\s*>",
            re.DOTALL,
        ),
    ),
)


MANUAL_TARGETS = (
    {
        "path": "components/esm3/esmreader.hpp",
        "anchor": "void getExact(void* x, std::size_t size)",
        "classification": "blocking_conversion",
        "boundary": "ESM3/ESP and save input",
        "finding": "getT/getExact reads arithmetic and enum storage directly with no endian conversion.",
    },
    {
        "path": "components/esm3/esmwriter.hpp",
        "anchor": "write(reinterpret_cast<const char*>(&data), sizeof(T))",
        "classification": "blocking_conversion",
        "boundary": "ESM3/save output",
        "finding": "writeT emits host object representation directly.",
    },
    {
        "path": "components/esm4/reader.hpp",
        "anchor": "mStream->read((char*)&t, sizeof(T))",
        "classification": "blocking_conversion",
        "boundary": "ESM4 plugin input",
        "finding": "templated scalar reads use host object representation directly.",
    },
    {
        "path": "components/bsa/bsafile.cpp",
        "anchor": "output.write(reinterpret_cast<char*>(offsets.data()), sizeof(uint32_t) * offsets.size())",
        "classification": "blocking_conversion",
        "boundary": "TES3 BSA index input/output",
        "finding": "index arrays and hashes are read/written as native typed storage.",
    },
    {
        "path": "components/bsa/compressedbsafile.cpp",
        "anchor": "input.read(reinterpret_cast<char*>(&mHeader), sizeof(mHeader))",
        "classification": "blocking_conversion",
        "boundary": "compressed BSA input",
        "finding": "a complete header struct and later integer fields are read directly.",
    },
    {
        "path": "components/misc/compression.cpp",
        "anchor": "std::memcpy(result.data(), &originalSize, sizeof(originalSize))",
        "classification": "blocking_conversion",
        "boundary": "LZ4 wrapper/cache framing",
        "finding": "the prefix is host-native size_t, so both width and byte order are host-dependent.",
    },
    {
        "path": "components/nif/nifstream.hpp",
        "anchor": "if constexpr (Misc::IS_BIG_ENDIAN)",
        "classification": "endian_aware_verify_with_fixture",
        "boundary": "NIF typed input",
        "finding": "typed arithmetic buffers explicitly swap on big-endian hosts.",
    },
    {
        "path": "components/serialization/binaryreader.hpp",
        "anchor": "value = Misc::toLittleEndian(value)",
        "classification": "endian_aware_verify_with_fixture",
        "boundary": "generic binary serialization input",
        "finding": "arithmetic values are converted from canonical little-endian storage.",
    },
    {
        "path": "components/serialization/binarywriter.hpp",
        "anchor": "T coverted = Misc::toLittleEndian(value)",
        "classification": "endian_aware_verify_with_fixture",
        "boundary": "generic binary serialization output",
        "finding": "arithmetic values are converted to canonical little-endian storage.",
    },
    {
        "path": "components/lua/serialization.cpp",
        "anchor": "v = Misc::toLittleEndian(v)",
        "classification": "endian_aware_verify_with_fixture",
        "boundary": "Lua serialization",
        "finding": "primitive serialization explicitly uses little-endian conversion.",
    },
)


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


def source_files(source: Path) -> list[Path]:
    result: list[Path] = []
    for root_name in SCAN_ROOTS:
        root = source / root_name
        result.extend(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in SOURCE_SUFFIXES)
    return sorted(result, key=lambda path: path.relative_to(source).as_posix())


def scan_file(source: Path, path: Path) -> list[dict[str, object]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    findings: list[dict[str, object]] = []
    seen: set[tuple[str, int]] = set()
    for pattern in PATTERNS:
        for match in pattern.expression.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            key = (pattern.name, line)
            if key in seen:
                continue
            seen.add(key)
            first_line = max(0, line - 1)
            last_line = min(len(lines), text.count("\n", 0, match.end()) + 1)
            snippet = " ".join(part.strip() for part in lines[first_line:last_line]).strip()
            findings.append(
                {
                    "category": pattern.name,
                    "description": pattern.description,
                    "path": path.relative_to(source).as_posix(),
                    "line": line,
                    "snippet": snippet[:500],
                }
            )
    return findings


def locate_manual_targets(source: Path) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for target in MANUAL_TARGETS:
        path = source / str(target["path"])
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        line = next((index for index, value in enumerate(lines, 1) if str(target["anchor"]) in value), None)
        if line is None:
            raise RuntimeError(f"Manual audit anchor not found: {target['path']}: {target['anchor']}")
        item = dict(target)
        item.pop("anchor")
        item["line"] = line
        item["sha256"] = sha256(path)
        result.append(item)
    return result


def write_markdown(report: dict[str, object], path: Path) -> None:
    summary = report["summary"]
    manual = report["manual_classifications"]
    findings = report["candidate_findings"]
    lines = [
        "# WP-020 OpenMW Endian Audit",
        "",
        f"Upstream commit: `{report['upstream']['commit']}`",
        f"Tree state: `{report['upstream']['tree_state']}`",
        f"Source files scanned: {summary['source_files_scanned']}",
        f"Regex review candidates: {summary['candidate_count']}",
        "",
        "The automated matches are review candidates, not automatic defect claims. The manual table records the first",
        "confirmed boundaries that must be converted or fixture-tested before their PS3 runtime paths are enabled.",
        "",
        "## Candidate counts",
        "",
        "| Category | Count |",
        "|---|---:|",
    ]
    for category, count in summary["by_category"].items():
        lines.append(f"| `{category}` | {count} |")
    lines.extend(
        [
            "",
            "## Manual classifications",
            "",
            "| Boundary | Classification | Evidence | Finding |",
            "|---|---|---|---|",
        ]
    )
    for item in manual:
        finding = str(item["finding"]).replace("|", "\\|")
        lines.append(
            f"| {item['boundary']} | `{item['classification']}` | `{item['path']}:{item['line']}` | {finding} |"
        )
    lines.extend(
        [
            "",
            "## First conversion gates",
            "",
            "1. Route ESM3/ESM4 scalar reads and ESM3 writes through explicit little-endian primitives.",
            "2. Convert TES3 BSA and compressed-BSA headers, offsets, counts, and hashes field by field.",
            "3. Replace the LZ4 wrapper's native `size_t` prefix with a versioned fixed-width cache header.",
            "4. Run format-specific native, forced-big, and later real-PS3 semantic fixtures before enabling each path.",
            "5. Treat RSX/SPU structures as separate explicit boundaries; this audit does not declare GPU or mailbox layout safe.",
            "",
            "## Candidate appendix",
            "",
        ]
    )
    for finding in findings:
        lines.append(
            f"- `{finding['category']}` `{finding['path']}:{finding['line']}` — `{finding['snippet']}`"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    repository = Path(__file__).resolve().parents[1]
    parser.add_argument("--source", type=Path, default=repository / "upstream" / "openmw")
    parser.add_argument("--output-dir", type=Path, default=repository / "reports" / "endian")
    args = parser.parse_args()

    source = args.source.resolve()
    output = args.output_dir.resolve()
    files = source_files(source)
    findings = [finding for path in files for finding in scan_file(source, path)]
    findings.sort(key=lambda item: (str(item["path"]), int(item["line"]), str(item["category"])))
    counts = Counter(str(item["category"]) for item in findings)
    status = git(source, "status", "--porcelain=v1", "--untracked-files=no")
    report: dict[str, object] = {
        "schema_version": 1,
        "work_package": "WP-020",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "upstream": {
            "path": source.as_posix(),
            "commit": git(source, "rev-parse", "HEAD"),
            "tree_state": "clean" if not status else "tracked_changes_present",
        },
        "summary": {
            "source_files_scanned": len(files),
            "candidate_count": len(findings),
            "by_category": dict(sorted(counts.items())),
            "blocking_manual_boundaries": sum(
                item["classification"] == "blocking_conversion" for item in MANUAL_TARGETS
            ),
        },
        "manual_classifications": locate_manual_targets(source),
        "candidate_findings": findings,
        "limitations": [
            "Regex matches require human review and may include safe in-memory or graphics casts.",
            "This source audit does not prove any complete file format on real PS3 hardware.",
            "Third-party dependency internals outside apps/components are handled by WP-030 and format fixtures.",
        ],
    }

    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "openmw-endian-audit.json"
    markdown_path = output / "openmw-endian-audit.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(report, markdown_path)
    print(f"Wrote {json_path}")
    print(f"Wrote {markdown_path}")
    print(f"Candidates: {len(findings)} across {len(files)} source files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
