#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
    echo "usage: $0 NIFLY_SOURCE BUILD_DIR" >&2
    exit 2
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
nifly_source="$(realpath "$1")"
build_dir="$2"
expected_commit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["nifly"]["commit"])' \
    "$repo_root/config/nif-content-tool-lock.json")"
actual_commit="$(git -C "$nifly_source" rev-parse HEAD)"
if [[ "$actual_commit" != "$expected_commit" ]]; then
    echo "nifly commit mismatch: expected $expected_commit, got $actual_commit" >&2
    exit 1
fi
# The checkout may be shared with Windows Git, so normalize CRLF exactly as a
# core.autocrlf checkout would before deciding whether source content is dirty.
if [[ -n "$(git -c core.autocrlf=true -C "$nifly_source" status --porcelain=v1 --untracked-files=all)" ]]; then
    echo "nifly checkout is dirty; refusing a non-reproducible content-tool build" >&2
    exit 1
fi

cmake -S "$repo_root/tools/nif_content_exporter" -B "$build_dir" -G Ninja \
    -DNIFLY_SOURCE="$nifly_source" \
    -DCMAKE_BUILD_TYPE=Release
cmake --build "$build_dir" --parallel
