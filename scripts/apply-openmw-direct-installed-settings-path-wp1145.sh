#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1145-ps3-direct-installed-settings-path.patch")"
marker="/dev_hdd0/tmp/openmw_ps3_wp1145_settings_path.txt"

if grep -Fq "${marker}" "${source_root}/components/settings/settings.cpp"; then
    grep -Fq 'OpenMW-WP1145' "${source_root}/apps/openmw/main.cpp" || {
        printf 'WP1145 partial state: settings marker exists without logging identity\n' >&2
        exit 1
    }
    printf 'WP1145_OPENMW_DIRECT_SETTINGS_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"

grep -Fq "${marker}" "${source_root}/components/settings/settings.cpp"
grep -Fq 'OpenMW-WP1145' "${source_root}/apps/openmw/main.cpp"
printf 'WP1145_OPENMW_DIRECT_SETTINGS_APPLIED source=%s\n' "${source_root}"
