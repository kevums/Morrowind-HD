#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1170-ps3-native-ui-batch-retirement.patch")"
render_manager="${source_root}/components/myguiplatform/myguirendermanager.cpp"

if grep -Fq 'mNativeBatchPending' "${render_manager}"; then
    printf 'WP1170_NATIVE_UI_BATCH_RETIREMENT_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

grep -Fq 'static const int sNumBuffers = 1;' "${render_manager}" || {
    printf 'WP1170 requires the cumulative PS3 single-buffer MyGUI source\n' >&2
    exit 1
}
grep -Fq 'backend reason' "${render_manager}" || {
    printf 'WP1170 requires the WP1168 native UI rejection detail source\n' >&2
    exit 1
}

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'if (!mNativeBatchPending)' "${render_manager}"
grep -Fq 'mNativeBatchPending = false;' "${render_manager}"
printf 'WP1170_NATIVE_UI_BATCH_RETIREMENT_APPLIED source=%s\n' "${source_root}"
