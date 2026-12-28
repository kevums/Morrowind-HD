#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
source_root="$(realpath "${1:?usage: $0 <openmw-source-root>}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1288-ps3-osg-setter-clock-control.patch"

grep -Fq 'OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1' \
  "${source_root}/components/nifosg/nifloader.cpp"
if grep -Fq 'OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1' \
    "${source_root}/components/nifosg/nifloader.cpp"; then
    printf 'WP1288 OSG setter clock control is already applied: %s\n' "${source_root}" >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'mArraySetterClockProbeCount' \
  "${source_root}/components/nifosg/nifloader.hpp"
grep -Fq 'OPENMW_PS3_WP1288_OSG_SETTER_CLOCK_CONTROL schema=1' \
  "${source_root}/components/nifosg/nifloader.cpp"
printf 'WP1288_OSG_SETTER_CLOCK_CONTROL_APPLIED source=%s\n' "${source_root}"
