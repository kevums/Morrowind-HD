#!/usr/bin/env python3
"""Compare semantic JSON produced by native and forced-endian fixture tests."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def compare(expected: Any, actual: Any, location: str, tolerance: float) -> list[str]:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return [] if expected is actual else [f"{location}: expected {expected!r}, got {actual!r}"]
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if isinstance(expected, float) or isinstance(actual, float):
            if math.isclose(float(expected), float(actual), rel_tol=tolerance, abs_tol=tolerance):
                return []
        elif expected == actual:
            return []
        return [f"{location}: expected {expected!r}, got {actual!r}"]
    if type(expected) is not type(actual):
        return [f"{location}: expected {type(expected).__name__}, got {type(actual).__name__}"]
    if isinstance(expected, dict):
        problems: list[str] = []
        if expected.keys() != actual.keys():
            problems.append(
                f"{location}: key mismatch expected={sorted(expected)} actual={sorted(actual)}"
            )
        for key in expected.keys() & actual.keys():
            problems.extend(compare(expected[key], actual[key], f"{location}.{key}", tolerance))
        return problems
    if isinstance(expected, list):
        if len(expected) != len(actual):
            return [f"{location}: expected {len(expected)} items, got {len(actual)}"]
        problems: list[str] = []
        for index, (left, right) in enumerate(zip(expected, actual, strict=True)):
            problems.extend(compare(left, right, f"{location}[{index}]", tolerance))
        return problems
    return [] if expected == actual else [f"{location}: expected {expected!r}, got {actual!r}"]


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", type=Path, required=True)
    parser.add_argument("--actual", type=Path, action="append", required=True)
    parser.add_argument("--float-tolerance", type=float, default=1e-6)
    args = parser.parse_args()

    expected = load_json(args.expected)
    expected_hash = hashlib.sha256(canonical_bytes(expected)).hexdigest()
    failed = False
    for path in args.actual:
        actual = load_json(path)
        problems = compare(expected, actual, "$", args.float_tolerance)
        actual_hash = hashlib.sha256(canonical_bytes(actual)).hexdigest()
        if problems:
            failed = True
            print(f"FAIL {path}: semantic_sha256={actual_hash}")
            for problem in problems:
                print(f"  {problem}")
        else:
            print(f"PASS {path}: semantic_sha256={actual_hash}")
    print(f"EXPECTED semantic_sha256={expected_hash}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
