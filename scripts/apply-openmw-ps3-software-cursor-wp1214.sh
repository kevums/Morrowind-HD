#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
target="${source_root}/apps/openmw/mwgui/windowmanagerimp.cpp"
marker="OPENMW_PS3_SOFTWARE_CURSOR schema=1"

if grep -Fq "${marker}" "${target}"; then
    printf 'WP1214 software cursor overlay already applied: %s\n' "${source_root}"
    exit 0
fi
patch --batch --forward -d "${source_root}" -p1 \
    < "${root}/overlays/openmw-0.51.0/wp1214-ps3-software-cursor.patch"
grep -Fq "${marker}" "${target}"
printf 'WP1214 software cursor overlay applied: %s\n' "${source_root}"
