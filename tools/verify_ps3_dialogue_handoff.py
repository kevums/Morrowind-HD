#!/usr/bin/env python3
"""Verify the PPU dialogue setup removed deep-copy work and retained node transfer.

Inspect bounded ELFv1 function extents in unstripped images. This integration
check complements the real-INFO host tests and full-GOTY runtime fixture.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from verify_ps3_direct_vbo import function_extent, CALL, INSTRUCTION

SYMBOL = "._ZN3ESM8Dialogue5setUpEv"


def inspect(path, objdump, output):
    start, stop = function_extent(path, objdump, SYMBOL)
    assembly = subprocess.run(
        [str(objdump), "-d", f"--start-address={start}", f"--stop-address={stop}", str(path)],
        check=True, capture_output=True, text=True).stdout
    if f"<{SYMBOL}>:" not in assembly or not INSTRUCTION.search(assembly):
        raise ValueError("Dialogue setup instructions not found")
    output.write_text(assembly, encoding="utf-8")
    calls = CALL.findall(assembly)
    return {
        "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "assembly_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "start": start, "bytes": stop-start, "instructions": len(INSTRUCTION.findall(assembly)),
        "calls": calls,
        "new_calls": sum(call == "._Znwm" for call in calls),
        "string_assign_calls": sum("basic_string" in call and "9_M_assign" in call for call in calls),
        "condition_copy_calls": sum("uninitialized_copy" in call and "DialogueCondition" in call for call in calls),
        "list_transfer_calls": sum("_List_node_base11_M_transfer" in call for call in calls),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    control = inspect(args.control, args.objdump, args.output / "control-dialogue.s")
    candidate = inspect(args.candidate, args.objdump, args.output / "candidate-dialogue.s")
    checks = {
        "control_allocates": control["new_calls"] > 0,
        "control_copies_strings": control["string_assign_calls"] > 0,
        "control_copies_conditions": control["condition_copy_calls"] > 0,
        "candidate_no_new_calls": candidate["new_calls"] == 0,
        "candidate_no_string_assign": candidate["string_assign_calls"] == 0,
        "candidate_no_condition_copy": candidate["condition_copy_calls"] == 0,
        "candidate_transfers_nodes": candidate["list_transfer_calls"] == 1,
        "images_differ": candidate["sha256"] != control["sha256"],
    }
    result = {"schema_version": 1, "control": control, "candidate": candidate,
              "checks": checks, "passed": all(checks.values())}
    (args.output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": checks, "passed": result["passed"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
