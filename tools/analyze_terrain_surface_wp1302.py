#!/usr/bin/env python3
"""Audit the same-executable A8 selector trial without changing the weighted gates."""
import argparse
import json
from pathlib import Path

from analyze_nearby_baseline_wp1297 import analyze, sha
from analyze_terrain_depth_routing_wp1300 import inspect_weighted_base, records

EBOOT = "030568d046e0ad3a8b5d7d11621cfc4d6a228652edc96d5061569956dc5585dd"
SELECTOR = "./USRDIR/openmw/wp1025-main-display-a8.enabled"
MARKER = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8_RESULT"
TTY_MARKER = "OPENMW_PS3_WP1025_MAIN_DISPLAY_A8"


def inspect_marker(tty, marker_text):
    # RsxRenderDevice emits a short console row and a detailed file row.
    # They deliberately have different names and fields in the pinned image.
    tty_rows, file_rows = records(tty, TTY_MARKER), records(marker_text, MARKER)
    expected = {"schema": "1", "enabled": "1", "surface_scope": "main_display_only",
                "surface_format": "a8r8g8b8", "same_storage": "1", "ordinary_submission": "1",
                "diagnostic_draw": "0", "diagnostic_clear": "0", "submission_readback": "0"}
    return (len(tty_rows) == len(file_rows) == 1
            and tty_rows[0] == {key: expected[key] for key in ("schema", "enabled", "surface_format")}
            and file_rows[0] == expected)


def manifest(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name in result:
            raise ValueError("Duplicate manifest path")
        result[name] = digest
    return result


def selector_only(control, candidate):
    return (set(candidate) - set(control) == {SELECTOR} and not set(control) - set(candidate)
            and all(candidate[name] == digest for name, digest in control.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--output-name", choices=("wp1302-terrain-surface-result.json",
                        "wp1302-terrain-surface-result-v2.json"),
                        default="wp1302-terrain-surface-result.json")
    args = parser.parse_args()
    stage, evidence, control = args.stage.resolve(), args.evidence.resolve(), args.control.resolve()
    output = evidence / args.output_name
    if output.exists():
        raise FileExistsError("Refusing to overwrite surface evidence")
    base_path = evidence / "wp1302-nearby-result.json"
    base = json.loads(base_path.read_text(encoding="utf-8"))
    checked = analyze(stage, evidence, base["base_runner_exit_code"], expected_eboot=EBOOT,
                      expected_work_package="WP-1302-NEARBY-RENDER-CENSUS", census=True)
    tty = (evidence / "TTY.log").read_text(encoding="utf-8", errors="replace")
    result = inspect_weighted_base(tty)
    checks = result["checks"]
    checks["nearby_capture_audit_revalidated"] = checked["passed"] and base["passed"] and (
        checked["checks"] == base["checks"]) and all(checked[key] == base.get(key) for key in (
            "eboot_sha256", "stage_result_sha256", "inherited_result_sha256", "record_audit_sha256",
            "tty_sha256", "rpcs3_log_sha256", "late_readback"))
    marker_path = evidence / "openmw_ps3_wp1025_main_display_a8.txt"
    checks["ordinary_a8_surface_observed"] = marker_path.is_file() and inspect_marker(
        tty, marker_path.read_text(encoding="utf-8"))
    trace_path = evidence / "wp1302-a8-trace-audit.json"
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    checks["prior_a8_trace_restored"] = trace["restored"] and trace["original_sha256"] == trace["restored_sha256"]
    before, after = manifest(control / "PAYLOAD-SHA256SUMS"), manifest(stage / "PAYLOAD-SHA256SUMS")
    checks["pinned_wp1301_control"] = (sha(control / "result.json") ==
        "3c78a73a03a80d9e6aa99deb8026033f04cd3f061b55ae4aedfe76424904cd97" and
        sha(control / "PAYLOAD-SHA256SUMS") == "209e6b192e4c122459e74bd147f28179e723261a9c7dad10baed9e8125d67be1")
    checks["only_selector_payload_added"] = len(before) == 409 and len(after) == 410 and selector_only(before, after)
    checks["all_control_and_candidate_payloads_verify"] = all(
        sha(folder / "stage" / name) == digest for folder, entries in ((control, before), (stage, after))
        for name, digest in entries.items())
    checks["same_executable"] = sha(control / "stage/USRDIR/EBOOT.BIN") == sha(stage / "stage/USRDIR/EBOOT.BIN") == EBOOT
    result.update({"schema_version": 2, "work_package": "WP-1302-TERRAIN-SURFACE-RPCS3",
        "passed": all(checks.values()), "eboot_sha256": EBOOT, "nearby_analysis_sha256": sha(base_path),
        "tty_sha256": sha(evidence / "TTY.log"), "a8_marker_sha256": sha(marker_path) if marker_path.is_file() else None,
        "a8_trace_audit_sha256": sha(trace_path), "visual_correctness_validated": False,
        "physical_ps3_evidence": False, "frame_cost_validated": False, "production_baseline_promoted": False,
        "scope": "Existing A8 main-display selector on the exact WP1301 executable. Weighted gates unchanged. "
                 "Direct image/corruption review remains required; this is not a controlled-weather FPS comparison."})
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": checks}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
