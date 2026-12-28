#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
marker='OPENMW_PS3_WP1218_MODEL_RADIUS_CACHE_CHUNK'
if grep -Fq "${marker}" "${source_root}/apps/openmw/mwrender/objectpaging.cpp"; then
    printf 'OPENMW_PS3_WP1218_MODEL_RADIUS_CACHE already_applied=1\n'
    exit 0
fi
git -C "${source_root}" apply \
    "${root}/overlays/openmw-0.51.0/wp1218-ps3-distant-model-radius-cache.patch"
grep -Fq "${marker}" "${source_root}/apps/openmw/mwrender/objectpaging.cpp"
printf 'OPENMW_PS3_WP1218_MODEL_RADIUS_CACHE applied=1\n'
