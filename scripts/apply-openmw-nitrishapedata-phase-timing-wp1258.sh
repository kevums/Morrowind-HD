#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
marker='OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE'
if grep -Fq "${marker}" "${source_root}/components/resource/scenemanager.cpp"; then
    printf 'OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE already_applied=1\n'
    exit 0
fi
grep -Fq 'OPENMW_PS3_WP1257_NIF_RECORD_CLASS' "${source_root}/components/resource/scenemanager.cpp"
git -C "${source_root}" apply --recount \
    "${root}/overlays/openmw-0.51.0/wp1258-ps3-nitrishapedata-phase-timing.patch"
grep -Fq "${marker}" "${source_root}/components/resource/scenemanager.cpp"
printf 'OPENMW_PS3_WP1258_NITRISHAPEDATA_PHASE applied=1\n'
