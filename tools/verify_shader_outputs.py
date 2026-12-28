#!/usr/bin/env python3
"""Verify original shader sources and deterministic cgcomp outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    repository = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock", type=Path, default=repository / "config" / "shader-toolchain-lock.json")
    parser.add_argument("--build-dir", type=Path, required=True)
    args = parser.parse_args()

    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    output_root = args.build_dir.resolve() / "platform" / "ps3" / "rsx"
    problems: list[str] = []
    verified: list[dict[str, str]] = []
    for shader in lock["shaders"]:
        source = repository / shader["source"]
        output = output_root / shader["output"]
        for kind, path, expected in (
            ("source", source, shader["source_sha256"]),
            ("output", output, shader["output_sha256"]),
        ):
            if not path.is_file():
                problems.append(f"missing {kind}: {path}")
                continue
            actual = sha256(path)
            if actual != expected:
                problems.append(f"{kind} hash mismatch for {shader['stage']}: expected {expected}, got {actual}")
        verified.append(
            {
                "stage": shader["stage"],
                "source": shader["source_sha256"],
                "output": shader["output_sha256"],
            }
        )

    if problems:
        for problem in problems:
            print(f"ERROR: {problem}")
        return 1
    print(json.dumps({"status": "verified", "shaders": verified}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
