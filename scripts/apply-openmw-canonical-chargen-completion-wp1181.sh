#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-${OPENMW_PS3_OPENMW_SOURCE:?Pass the applied OpenMW source root or set OPENMW_PS3_OPENMW_SOURCE}}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1181-ps3-canonical-chargen-completion.patch"

if git -C "${source_root}" apply --reverse --check "${patch_file}" >/dev/null 2>&1; then
    printf 'WP1181 OpenMW overlay already applied: %s\n' "${source_root}"
    exit 0
fi
git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'OPENMW_PS3_WP1181_CHARGEN_COMPLETION_CONFIG' \
    "${source_root}/apps/openmw/mwinput/inputmanagerimp.cpp"
grep -Fq 'OPENMW_PS3_WP1181_CHARGEN schema=1 stage=review_accepted' \
    "${source_root}/apps/openmw/mwgui/charactercreation.cpp"
printf 'WP1181_OPENMW_OVERLAY_APPLIED source=%s\n' "${source_root}"
