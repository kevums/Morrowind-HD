#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then
    echo "usage: $0 NIFLY_SOURCE FRESH_BUILD_DIR" >&2
    exit 2
fi
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
nifly_source="$(realpath "$1")"
build_dir="$2"
if [[ -e "$build_dir" ]]; then
    echo 'Build directory must be new' >&2
    exit 1
fi
expected_commit="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["nifly"]["commit"])' "$repo_root/config/nif-content-tool-lock.json")"
if [[ "$(git -C "$nifly_source" rev-parse HEAD)" != "$expected_commit" ]] ||
   [[ -n "$(git -c core.autocrlf=true -C "$nifly_source" status --porcelain=v1 --untracked-files=all)" ]]; then
    echo 'Expected the unchanged pinned nifly checkout' >&2
    exit 1
fi
cmake -S "$repo_root/tools/nif_render_state_inspector" -B "$build_dir" -G Ninja \
    -DNIFLY_SOURCE="$nifly_source" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build_dir" --parallel 1
if [[ "$(git -C "$nifly_source" rev-parse HEAD)" != "$expected_commit" ]] ||
   [[ -n "$(git -c core.autocrlf=true -C "$nifly_source" status --porcelain=v1 --untracked-files=all)" ]]; then
    echo 'Pinned nifly checkout changed during the build' >&2
    exit 1
fi
