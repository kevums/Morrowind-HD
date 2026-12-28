#!/usr/bin/env bash
set -euo pipefail

source_root="${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}"
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
patch_path="${repo_root}/overlays/openmw-0.51.0/wp1197-ps3-adaptive-object-paging.patch"

if git -C "${source_root}" apply --recount --reverse --check "${patch_path}" >/dev/null 2>&1; then
    printf 'OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING already_applied=1\n'
    exit 0
fi

git -C "${source_root}" apply --recount --check "${patch_path}"
git -C "${source_root}" apply --recount "${patch_path}"
printf 'OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING applied=1\n'
