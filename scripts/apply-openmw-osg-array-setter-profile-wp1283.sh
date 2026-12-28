#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${root}/overlays/openmw-0.51.0/wp1283-ps3-osg-array-setter-profile.patch"

git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'OPENMW_PS3_WP1283_OSG_ARRAY_SETTER_PROFILE schema=1' "${source_root}/components/nifosg/nifloader.cpp"
