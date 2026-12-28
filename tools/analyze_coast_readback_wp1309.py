#!/usr/bin/env python3
"""Audit closed coast color/depth captures; does not establish visual parity or FPS."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def inspect(marker, ppm):
    lines = marker.strip().splitlines()
    row = dict(re.findall(r"(\w+)=([^ ]+)", lines[0])) if len(lines) == 1 else {}
    def number(key):
        value = row.get(key, "")
        return int(value) if value.isdigit() else -1
    pixels = 1280 * 720
    header = b"P6\n1280 720\n255\n"
    checks = {
        "one_successful_color_capture": len(lines) == 1
            and lines[0].startswith("OPENMW_PS3_NATIVE_WORLD_READBACK ")
            and all(row.get(k) == v for k, v in {
                "schema": "2", "status": "captured", "width": "1280", "height": "720",
                "pixels": str(pixels), "image_written": "1", "passed": "1"}.items()),
        "complete_720p_rgb_bytes": ppm.startswith(header)
            and len(ppm) == len(header) + pixels * 3
            and number("image_bytes") == len(ppm),
        # The upper-left sky retains the cleared Z24S8 value; the coast must
        # contribute depth elsewhere. WP1309 v1 instead returned an all-zero plane.
        "coast_depth_clear_and_geometry_present": row.get("depth_first") == "0xffffff00"
            and 0 < number("depth_different") < pixels,
    }
    return {"checks": checks, "passed": all(checks.values()), "marker": row}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--expected-eboot", required=True)
    parser.add_argument("--work-package", choices=(1307, 1309), default=1309, type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", args.expected_eboot):
        parser.error("Expected EBOOT must be a lowercase SHA-256")
    evidence = args.evidence.resolve()
    output = evidence / "wp1309-coast-readback-result.json"
    if output.exists():
        raise FileExistsError("Refusing to overwrite capture evidence")
    prefix = f"wp{args.work_package}"
    nearby = json.loads((evidence / f"{prefix}-nearby-result.json").read_text())
    terrain = json.loads((evidence / f"{prefix}-terrain-routing-result.json").read_text())
    runtime = json.loads((evidence / "result.json").read_text())
    marker = (evidence / "openmw_ps3_wp1298_nearby_readback.txt").read_bytes()
    ppm = (evidence / "openmw_ps3_wp1298_nearby_frame.ppm").read_bytes()
    result = inspect(marker.decode("utf-8"), ppm)
    checks = result["checks"]
    checks["nearby_and_terrain_checks_pass"] = all(report.get("passed") is True
        and bool(report.get("checks")) and all(report["checks"].values()) for report in (nearby, terrain))
    checks["executable_identity_agrees"] = all(report.get("eboot_sha256") == args.expected_eboot
        for report in (nearby, terrain, runtime))
    checks["capture_hashes_match_nearby_audit"] = (
        hashlib.sha256(ppm).hexdigest() == nearby.get("late_readback", {}).get("ppm_sha256")
        and hashlib.sha256(marker).hexdigest() == nearby.get("late_readback", {}).get("marker_sha256"))
    result.update({"schema_version": 1, "work_package": "WP-1309-COAST-READBACK",
        "eboot_sha256": args.expected_eboot, "passed": all(checks.values()),
        "visual_correctness_validated": False, "physical_ps3_evidence": False,
        "scope": "Color capture completeness and nonconstant coast depth; image inspection remains separate."})
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"passed": result["passed"], "checks": checks}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
