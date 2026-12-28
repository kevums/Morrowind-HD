"""Check schema migration against bytes produced by the actual capture writer."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import analyze_shadow_capture_pair as capture


def rejected(operation, message: str) -> bool:
    try:
        operation()
    except ValueError as error:
        assert message in str(error), str(error)
        return True
    raise AssertionError("invalid capture was accepted")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output_root", type=Path)
    args = parser.parse_args()
    original = args.capture.read_bytes()
    start, _, _, count, _ = capture.packet_start(original)
    assert capture.u32(original, 8) == 2 and count == 16
    assert [original[start + i * capture.PACKET_RECORD_BYTES + 18] for i in range(count)] == list(range(16))
    args.output_root.mkdir(parents=True, exist_ok=False)
    checks = {}
    for version in (1, 2):
        base = bytearray(original)
        struct.pack_into("<I", base, 8, version)
        for i in range(count):
            offset = start + i * capture.PACKET_RECORD_BYTES
            base[offset + capture.PROGRAM_OFFSET] = capture.SHADOW_ALPHA_PROGRAM
            if version == 1:
                base[offset + 18] = 0  # Old reserved byte, not a zero-channel mask.
        second = bytearray(base)
        for i in range(count):
            offset = start + i * capture.PACKET_RECORD_BYTES
            struct.pack_into("<f", second, offset + capture.PROJECTION_10_OFFSET, 0.75)
            struct.pack_into("<f", second, offset + capture.MODEL_VIEW_11_OFFSET,
                             capture.f32(base, offset + capture.MODEL_VIEW_11_OFFSET) + 2.0)
        base_path = args.output_root / f"schema-{version}-base.omwps3lw"
        second_path = args.output_root / f"schema-{version}-second.omwps3lw"
        base_path.write_bytes(base)
        second_path.write_bytes(second)
        result = capture.analyze(base_path, second_path)
        assert result["reconstruction_exact"] and result["packets"] == count
        checks[f"schema_{version}_finite_delta_passed"] = True
        invalid = bytearray(base)
        invalid[start + 18] = 1 if version == 1 else 16
        checks[f"schema_{version}_invalid_mask_rejected"] = rejected(
            lambda: capture.packet_start(invalid), "color mask or reserved byte")
        invalid[start + 18] = base[start + 18]
        invalid[start + 19] = 1
        checks[f"schema_{version}_reserved_byte_rejected"] = rejected(
            lambda: capture.packet_start(invalid), "color mask or reserved byte")
        if version == 2:
            second[start + 18] = 1
            changed_path = args.output_root / "valid-mask-changed.omwps3lw"
            changed_path.write_bytes(second)
            checks["valid_mask_change_outside_matrix_delta_rejected"] = rejected(
                lambda: capture.analyze(base_path, changed_path), "outside the finite matrix delta")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    report = dict(work_package="WP-1325", checks=checks, passed=all(checks.values()),
                  source_capture=str(args.capture), source_capture_sha256=sha(args.capture),
                  actual_writer_capture_used=True,
                  analyzer_sha256=sha(ROOT / "tools/analyze_shadow_capture_pair.py"),
                  test_sha256=sha(Path(__file__)))
    (args.output_root / "result.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(f"WP1325_SHADOW_CAPTURE_COLOR_MASK_PASS checks={len(checks)} packets={count}")


if __name__ == "__main__":
    main()
