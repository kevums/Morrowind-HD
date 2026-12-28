#!/usr/bin/env python3
"""Check that the linked PPU VBO lookup uses the tested direct-scan path.

This is a binary integration check, not a substitute for behavioral tests.
The legacy control must call getArrayList; the candidate must omit it while
retaining the fresh-VBO allocation and constructor fallback.
"""

import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

SYMBOL = "._ZN3osg8Geometry29getOrCreateVertexBufferObjectEv"
CALL = re.compile(r"\bbl\s+[0-9a-f]+\s+<([^>]+)>")
INSTRUCTION = re.compile(r"^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+){4}", re.MULTILINE)


def function_extent(path, objdump, symbol=SYMBOL):
    # ELFv1 symbols point at descriptors. objdump's synthetic dot symbol has no
    # usable size, so --disassemble alone can continue through unrelated code.
    nm = objdump.with_name(objdump.name.replace("objdump", "nm"))
    symbols = subprocess.run([str(nm), "-S", "--defined-only", str(path)],
                             check=True, capture_output=True, text=True).stdout
    match = re.search(r"^([0-9a-f]+) ([0-9a-f]+) T " + re.escape(symbol.lstrip(".")) + r"$",
                      symbols, re.MULTILINE)
    if not match:
        raise ValueError(f"Descriptor symbol and size not found: {symbol}")
    descriptor, size = (int(part, 16) for part in match.groups())
    data = path.read_bytes()
    if data[:6] != b"\x7fELF\x02\x02" or len(data) < 64:
        raise ValueError("Expected ELF64 big-endian image")
    phoff = struct.unpack_from(">Q", data, 32)[0]
    phsize, phcount = struct.unpack_from(">HH", data, 54)
    loads = []
    for index in range(phcount):
        kind, flags, offset, address, _, filesz, _, _ = struct.unpack_from(
            ">IIQQQQQQ", data, phoff + index * phsize)
        if kind == 1:
            loads.append((flags, offset, address, filesz))
    for _, offset, address, filesz in loads:
        if address <= descriptor and descriptor + 8 <= address + filesz:
            start = struct.unpack_from(">Q", data, offset + descriptor - address)[0]
            if size > 0 and any(flags & 1 and addr <= start and start + size <= addr + length
                                for flags, _, addr, length in loads):
                return start, start + size
    raise ValueError(f"Descriptor/code extent is outside file-backed load segments: {symbol}")


def inspect(path, objdump, output):
    start, stop = function_extent(path, objdump)
    assembly = subprocess.run(
        [str(objdump), "-d", f"--start-address={start}", f"--stop-address={stop}", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    if f"<{SYMBOL}>:" not in assembly or not INSTRUCTION.search(assembly):
        raise ValueError(f"VBO lookup instructions not found in {path}")
    output.write_text(assembly, encoding="utf-8")
    calls = CALL.findall(assembly)
    return {
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "assembly_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "instructions": len(INSTRUCTION.findall(assembly)),
        "start": start,
        "bytes": stop - start,
        "calls": calls,
        "array_list_calls": sum("Geometry12getArrayList" in call for call in calls),
        "new_calls": sum(call == "._Znwm" for call in calls),
        "vbo_constructor_calls": sum(
            re.fullmatch(r"\._ZN3osg18VertexBufferObjectC[12]Ev", call) is not None
            for call in calls
        ),
        "container_calls": [call for call in calls if "St6vector" in call or "ref_ptr" in call],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    control = inspect(args.control, args.objdump, args.output / "control-vbo.s")
    candidate = inspect(args.candidate, args.objdump, args.output / "candidate-vbo.s")
    checks = {
        "legacy_collection_present": control["array_list_calls"] == 1,
        "candidate_collection_absent": candidate["array_list_calls"] == 0,
        "candidate_container_calls_absent": not candidate["container_calls"],
        "candidate_fresh_vbo_allocation_preserved": candidate["new_calls"] == 1,
        "candidate_fresh_vbo_constructor_preserved": candidate["vbo_constructor_calls"] == 1,
        "images_differ": control["sha256"] != candidate["sha256"],
    }
    result = {"schema_version": 1, "control": control, "candidate": candidate,
              "checks": checks, "passed": all(checks.values())}
    (args.output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": checks, "passed": result["passed"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
