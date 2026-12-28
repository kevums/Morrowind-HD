#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-${OPENMW_PS3_OPENMW_SOURCE:?Pass the applied OpenMW source root or set OPENMW_PS3_OPENMW_SOURCE}}")"
route_overlay="${repo_root}/overlays/openmw-0.51.0/wp1205-ps3-stereo-eye-route.patch"
separation_overlay="${repo_root}/overlays/openmw-0.51.0/wp1205-ps3-stereo-eye-separation.patch"

for overlay in "${route_overlay}" "${separation_overlay}"; do
    if ! git -C "${source_root}" apply --reverse --check "${overlay}" >/dev/null 2>&1; then
        git -C "${source_root}" apply --check "${overlay}"
        git -C "${source_root}" apply "${overlay}"
    fi
done
grep -Fq 'openmwPs3StereoEye' \
    "${source_root}/components/stereo/stereomanager.cpp"
grep -Fq '0.5 * ds->getEyeSeparation()' \
    "${source_root}/components/stereo/stereomanager.cpp"
printf 'WP1205_STEREO_EYE_OVERLAY_APPLIED source=%s\n' "${source_root}"
