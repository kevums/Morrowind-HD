#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1168-ps3-native-ui-rejection-detail.patch")"

if grep -Fq 'backend reason' \
    "${source_root}/components/myguiplatform/myguirendermanager.cpp"; then
    printf 'WP1168_NATIVE_UI_REJECTION_DETAIL_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

grep -Fq 'Native UI packet rejected with status' \
    "${source_root}/components/myguiplatform/myguirendermanager.cpp" || {
    printf 'WP1168 requires the cumulative native MyGUI bridge source\n' >&2
    exit 1
}

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'backend reason' \
    "${source_root}/components/myguiplatform/myguirendermanager.cpp"
printf 'WP1168_NATIVE_UI_REJECTION_DETAIL_APPLIED source=%s\n' "${source_root}"
