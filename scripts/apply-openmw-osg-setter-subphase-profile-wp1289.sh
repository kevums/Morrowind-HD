#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1289-ps3-osg-setter-subphase-profile.patch"

if grep -Fq 'OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE schema=1' \
        "${source_root}/components/nifosg/nifloader.cpp"; then
    printf 'WP1289 OSG setter subphase profile is already applied: %s\n' "${source_root}" >&2
    exit 1
fi

if ! git -C "${source_root}" apply --check --recount "${patch_file}"; then
    printf 'WP1289 source head at composition failure:\n' >&2
    sed -n '1,12l' "${source_root}/components/nifosg/nifloader.cpp" >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'OPENMW_PS3_WP1289_OSG_SETTER_SUBPHASE_PROFILE schema=1' \
    "${source_root}/components/nifosg/nifloader.cpp"
printf 'WP1289_OSG_SETTER_SUBPHASE_PROFILE_APPLIED source=%s\n' "${source_root}"
