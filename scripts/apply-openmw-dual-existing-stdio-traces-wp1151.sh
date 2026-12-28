#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1151-ps3-dual-existing-stdio-traces.patch")"

main_applied=0
settings_applied=0
grep -Fq 'OpenMW-WP1151' "${source_root}/apps/openmw/main.cpp" \
    && main_applied=1
grep -Fq 'parseOptionsBatchVariant() < 1149' \
    "${source_root}/components/settings/settings.cpp" \
    && settings_applied=1
if [[ "${main_applied}" == 1 && "${settings_applied}" == 1 ]]; then
    printf 'WP1151_OPENMW_DUAL_EXISTING_STDIO_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi
if [[ "${main_applied}" != "${settings_applied}" ]]; then
    printf 'WP1151 OpenMW overlay is only partially applied: main=%s settings=%s\n' \
        "${main_applied}" "${settings_applied}" >&2
    exit 1
fi

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'OpenMW-WP1151' "${source_root}/apps/openmw/main.cpp"
grep -Fq 'parseOptionsBatchVariant() < 1149' \
    "${source_root}/components/settings/settings.cpp"
printf 'WP1151_OPENMW_DUAL_EXISTING_STDIO_APPLIED source=%s\n' "${source_root}"
