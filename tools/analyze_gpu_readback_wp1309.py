#!/usr/bin/env python3
"""Require an actual GPU-source copy differential, including a same-source recheck."""
import argparse
import hashlib
import json
import re
from pathlib import Path

MODES = ("gpu_image_backend", "gpu_image_finish", "gpu_image_prefinish",
         "gpu_raw_backend", "gpu_raw_finish", "gpu_image_preflush", "gpu_image_raw_pair")
PIXELS = 1280 * 720 * 8


def inspect(text, runtime):
    rows = []
    for line in text.splitlines():
        if line.startswith("OPENMW_PS3_WP1309_TRANSFER_MODE "):
            rows.append(dict(re.findall(r"(\w+)=([^ ]+)", line)))
    checks = {
        "gpu_changing_double_buffer_fixture": bool(re.search(
            r"^OPENMW_PS3_WP1309_TRANSFER_BEGIN schema=1 width=1280 height=720 "
            r"src_pitch=7680 dst_pitch=7808 rows_per_band=134 rounds=8 modes=7 "
            r"source=gpu_scissored_clear format=x8r8g8b8 buffers=2 changing_seed=1 rgb_only=1$", text, re.M)),
        "all_seven_modes_in_order": [r.get("mode") for r in rows] == list(MODES),
        "runtime_completed_and_restored": runtime.get("complete") is True
            and runtime.get("timed_out") is False and runtime.get("original_files_restored") is True
            and runtime.get("guest_exited_zero") is True and runtime.get("static_decoder_observed") is True
            and runtime.get("faults") == [],
        "runtime_and_trace_modes_match": runtime.get("modes") == rows,
    }
    def count(row, key):
        value = row.get(key, "")
        return int(value) if value.isdigit() else -1
    checks["counts_and_flags_consistent"] = len(rows) == len(MODES) and all(
        count(r, "checked") == PIXELS and 0 <= count(r, "mismatches") <= PIXELS
        and 0 <= count(r, "failed_bands") <= 48
        and r.get("passed") == str(int(count(r, "mismatches") == 0))
        and (count(r, "failed_bands") == 0) == (count(r, "mismatches") == 0)
        for r in rows)
    by_name = {r.get("mode"): r for r in rows}
    checks["image_paths_reproduce_corruption"] = all(
        count(by_name.get(name, {}), "mismatches") > 0
        for name in (MODES[0], MODES[1], MODES[2], MODES[5], MODES[6]))
    checks["raw_paths_match_expected_pixels"] = all(
        count(by_name.get(name, {}), "mismatches") == 0 for name in (MODES[3], MODES[4]))
    pair = by_name.get(MODES[6], {})
    checks["same_source_raw_recheck_matches"] = count(pair, "raw_recheck_checked") == PIXELS \
        and count(pair, "raw_recheck_mismatches") == 0
    failed = sum(r.get("passed") == "0" for r in rows)
    checks["completion_marker_reconciles"] = bool(re.search(
        rf"^OPENMW_PS3_WP1309_TRANSFER_DONE schema=1 modes=7 failed_modes={failed} complete=1$", text, re.M))
    return {"checks": checks, "passed": all(checks.values()), "modes": rows,
            "paired_source_pixels": count(pair, "raw_recheck_checked")}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite the differential report")
    runtime = json.loads((args.evidence / "result.json").read_text(encoding="utf-8-sig"))
    result = inspect((args.evidence / "transfer-probe.txt").read_text(), runtime)
    files = [args.evidence / name for name in ("result.json", "transfer-probe.txt", "RPCS3.log", "effective-config.yml")]
    files += [args.probe / name for name in ("stage/USRDIR/EBOOT.BIN", "stage/PARAM.SFO",
              "probe-source.c", "RsxReadbackTransfer.h", "build-script.sh", "inline-savres.txt")]
    result["checks"]["actual_probe_image_matches_runtime"] = sha(files[4]) == runtime.get("eboot_sha256")
    result.update({"schema_version": 1, "work_package": "WP-1309",
        "passed": all(result["checks"].values()), "runtime": runtime,
        "files": {str(path): sha(path) for path in files},
        "production_helper_sha256": sha(args.probe / "RsxReadbackTransfer.h"),
        "gpu_copy_differential_reproduced": all(result["checks"].values()),
        "full_game_capture_verified": False, "physical_ps3_evidence": False, "hardware_fps_claim": False,
        "scope": "Scissored GPU clears in changing X8R8G8B8 double buffers; RGB oracle, seven copy modes. "
                 "Same-source image failure/raw success supports replacing the diagnostic capture copy. "
                 "No game geometry, presentation flips, framebuffer tiling/compression or hardware validation."})
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "checks": result["checks"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
