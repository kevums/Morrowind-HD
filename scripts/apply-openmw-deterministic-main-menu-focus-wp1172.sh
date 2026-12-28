#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "usage: $0 <openmw-source-root>" >&2
    exit 64
fi

source_root=$(realpath "$1")
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
patch_file="$repo_root/overlays/openmw-0.51.0/wp1172-ps3-deterministic-main-menu-focus.patch"

if [[ ! -f "$source_root/apps/openmw/mwgui/mainmenu.cpp" ]]; then
    echo "not an OpenMW source root: $source_root" >&2
    exit 66
fi
if git -C "$source_root" apply --reverse --check "$patch_file" >/dev/null 2>&1; then
    echo "WP1172 deterministic main-menu focus already applied"
    exit 0
fi
git -C "$source_root" apply --check "$patch_file"
git -C "$source_root" apply "$patch_file"
echo "WP1172 deterministic main-menu focus applied"
