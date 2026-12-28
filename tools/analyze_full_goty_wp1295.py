#!/usr/bin/env python3
"""Evaluate full-GOTY reintegration without changing inherited runtime evidence."""

import argparse
import hashlib
import json
import re
from pathlib import Path

EBOOT = "b57601a8b0fbaa9428794055ae5772f23852b9a65f8bb9e38344fba8cf14b8e1"
MASTERS = ["Morrowind.esm", "Tribunal.esm", "Bloodmoon.esm"]
ARCHIVES = [name.replace(".esm", ".bsa") for name in MASTERS]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(stage_root, evidence, base_exit, *, expected_eboot=EBOOT,
            work_package="WP-1295-FULL-GOTY-REINTEGRATION-RPCS3"):
    stage = json.loads((stage_root / "result.json").read_text(encoding="utf-8"))
    inherited_path = evidence / "result.json"
    inherited = json.loads(inherited_path.read_text(encoding="utf-8"))
    tty_path = evidence / "TTY.log"
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    cfg = (stage_root / "stage/USRDIR/openmw/openmw.cfg").read_text(encoding="utf-8")
    rpcs3_path = evidence / "RPCS3.log"
    rpcs3 = rpcs3_path.read_text(encoding="utf-8", errors="replace") if rpcs3_path.exists() else ""
    masters = re.findall(r"^content=(.+)$", cfg, re.MULTILINE)
    archives = re.findall(r"^fallback-archive=(.+)$", cfg, re.MULTILINE)
    announced = re.findall(r"Loading content file (Morrowind\.esm|Tribunal\.esm|Bloodmoon\.esm)\b", tty)
    opened = re.findall(r"Adding BSA archive [^\r\n]*/(Morrowind\.bsa|Tribunal\.bsa|Bloodmoon\.bsa)\b", tty)
    faults = [line for line in tty.splitlines() if re.search(r"bad_alloc|CELL_ENOMEM|Fatal error|Error loading", line, re.I)]
    rpcs3_faults = [line for line in rpcs3.splitlines() if "CELL_ENOMEM" in line]
    emulator_faults = [line for line in rpcs3.splitlines() if re.search(
        r"Access violation|Emulation has been frozen|PPU Trap!|JIT: Out of memory|Fatal error:", line)]
    memory = [int(value) for value in re.findall(r"(?:^| )available=(\d+)", tty, re.MULTILINE)]
    checks = {
        "full_goty_fixture_identity": stage.get("fixture_work_package") == "WP-1295-FULL-GOTY-REINTEGRATION",
        "exact_image": inherited.get("eboot_sha256") == expected_eboot
                       and sha(stage_root / "stage/USRDIR/EBOOT.BIN") == expected_eboot,
        "config_identity": sha(stage_root / "stage/USRDIR/openmw/openmw.cfg") == stage.get("config_sha256"),
        "emulator_log_available": bool(rpcs3),
        "no_emulator_faults": not emulator_faults,
        "all_masters_registered_in_order": masters == MASTERS,
        "all_archives_registered_in_order": archives == ARCHIVES,
        "all_master_loads_announced_in_order": announced == MASTERS,
        "all_archives_opened_in_order": opened == ARCHIVES,
        "post_load_world_reached": inherited.get("native_world_active_observed") is True,
        "inherited_production_passed": base_exit == 0 and inherited.get("production_gate_passed") is True
                                       and inherited.get("passed") is True,
        "no_allocation_or_loading_faults": not faults and not rpcs3_faults and inherited.get("fatal_lines", 1) == 0
                                           and inherited.get("cell_enomem_lines", 1) == 0,
        "memory_floor_passed": inherited.get("memory_floor_passed") is True,
    }
    return {
        "schema_version": 2,
        "work_package": work_package,
        "stage": str(stage_root), "evidence": str(evidence),
        "stage_result_sha256": sha(stage_root / "result.json"),
        "inherited_result_sha256": sha(inherited_path), "tty_sha256": sha(tty_path),
        "eboot_sha256": expected_eboot, "base_runner_exit_code": base_exit,
        "registered_content": masters, "registered_archives": archives,
        "content_load_announcements": announced, "opened_archives": opened,
        "checks": checks,
        "memory_sample_count": len(memory),
        "minimum_logged_available_bytes": min(memory) if memory else None,
        "inherited_minimum_available_bytes": inherited.get("minimum_available_bytes"),
        "memory_floor_bytes": inherited.get("memory_floor_bytes"),
        "distant_instances": inherited.get("total_object_instances_accepted"),
        "loading_or_allocation_faults": faults,
        "rpcs3_allocation_faults": rpcs3_faults,
        "emulator_faults": emulator_faults,
        "rpcs3_log_sha256": sha(rpcs3_path) if rpcs3_path.exists() else None,
        "inherited_passed": inherited.get("passed"),
        "passed": all(checks.values()),
        "full_expansion_gameplay_validated": False,
        "physical_ps3_evidence": False,
        "hardware_fps_claim": False,
        "scope": "Full master/archive loading in the inherited base-world save/exterior fixture; no expansion quest or expansion-cell completion claim.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--base-exit-code", type=int, required=True)
    parser.add_argument("--expected-eboot", default=EBOOT)
    parser.add_argument("--work-package", default="WP-1295-FULL-GOTY-REINTEGRATION-RPCS3")
    parser.add_argument("--output-name", default="wp1295-full-goty-result.json")
    args = parser.parse_args()
    if not re.fullmatch(r"wp\d+-[a-z0-9-]+\.json", args.output_name):
        parser.error("output name must be a work-package JSON filename")
    if not re.fullmatch(r"[0-9a-f]{64}", args.expected_eboot):
        parser.error("expected EBOOT must be a lowercase SHA-256")
    output = args.evidence / args.output_name
    if output.exists():
        raise FileExistsError("Refusing to overwrite an existing full-GOTY analysis")
    result = analyze(args.stage.resolve(), args.evidence.resolve(), args.base_exit_code,
                     expected_eboot=args.expected_eboot, work_package=args.work_package)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": result["checks"], "passed": result["passed"],
                      "minimum_available": result["inherited_minimum_available_bytes"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
